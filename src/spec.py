# -*- coding: utf-8 -*-
"""
spec.py — 单一数据源（Single Source of Truth）

整个项目最核心的一块。所有几何半径、所有尺寸数字，只允许从这里派生。
改一处 anchor，全图几何与标注同步更新，杜绝「图上画一套、标另一套」。

设计要点
--------
1. SPEC 里的几何量统一用「图面像素 px」存储，因为它们直接驱动 SVG 坐标。
2. 物理尺寸通过 scale (mm/px) 换算，scale 由唯一给定的实测基准反推：
       scale = given_mm / given_px
   例：原图标「内径200mm」，引线端点 1503→1879 = 376px ⇒ scale = 200/376。
3. 标注字符串一律经 fmt() 输出，禁止在绘图代码里手写数字。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Dict


def fmt(v: float) -> str:
    """统一数字格式：整数不带小数点，其余保留 1 位。"""
    x = round(float(v), 1)
    return str(int(x)) if x == int(x) else str(x)


@dataclass
class Spec:
    # ---- 唯一给定基准 ----
    anchor_name: str = "内径"
    anchor_mm: float = 200.0
    anchor_px: float = 376.0

    # ---- 图面几何（px）：器形母线端点半径、高度分段 ----
    geom: Dict[str, float] = field(default_factory=dict)

    # ---- 派生，勿手填 ----
    scale: float = field(init=False)

    def __post_init__(self) -> None:
        if self.anchor_px <= 0:
            raise ValueError("anchor_px 必须 > 0")
        self.scale = self.anchor_mm / self.anchor_px

    # ---------- 换算 ----------
    def mm(self, px: float) -> float:
        """图面 px → 物理 mm（保留 1 位）。"""
        return round(px * self.scale, 1)

    def D(self, key: str) -> float:
        """半径 key → 物理直径 mm。"""
        return self.mm(2 * self.geom[key])

    def L(self, key: str) -> str:
        """半径 key → 直径标注字符串。"""
        return fmt(self.D(key))

    def V(self, key: str) -> str:
        """几何量 key → 标注字符串（单值 mm）。"""
        return fmt(self.mm(self.geom[key]))

    def g(self, key: str) -> float:
        """取图面 px（绘图用）。"""
        return self.geom[key]

    # ---------- 一致性断言 ----------
    def check(self, endpoint_px: float = 2.0) -> Dict[str, object]:
        """校核：高度链闭合、唇厚与口径差一致、基准值回算一致。

        endpoint_px: 尺寸线两端相对器形母线的余量（图面 px），必须显式计入，
                     否则「348 vs 350」会被误判为不闭合。
        """
        G = self.geom
        out: Dict[str, object] = {"anchor": self.anchor_name,
                                  "anchor_mm": self.anchor_mm,
                                  "scale": round(self.scale, 6)}
        if all(k in G for k in ("h_up", "h_band", "h_dn", "h_foot", "H")):
            parts = sum(self.mm(G[k]) for k in ("h_up", "h_band", "h_dn", "h_foot"))
            parts += self.mm(endpoint_px)
            total = self.mm(G["H"])
            out["height_chain"] = {"parts": parts, "total": total,
                                   "endpoint_mm": self.mm(endpoint_px),
                                   "gap": round(total - parts, 1),
                                   "ok": abs(total - parts) <= 0.2}
        if all(k in G for k in ("R_RIM_OUT", "R_RIM_IN", "t_rim")):
            derived = round((self.D("R_RIM_OUT") - self.D("R_RIM_IN")) / 2, 1)
            declared = self.mm(G["t_rim"])
            out["rim_thickness"] = {"derived": derived, "declared": declared,
                                    "ok": abs(derived - declared) <= 0.1}
        out["anchor_roundtrip"] = abs(self.mm(self.anchor_px) - self.anchor_mm) < 0.05
        return out

    def summary_lines(self) -> list:
        """生成角注/文档用的统一基准说明（同样不许手写数字）。"""
        G = self.geom
        lines = [
            f"統一基準：{self.anchor_name} {fmt(self.anchor_mm)} mm "
            f"= 引線 {fmt(self.anchor_px)} px  ⇒  s = {self.scale:.4f} mm/px  ·  單位 mm",
        ]
        if "H" in G:
            lines.append(
                f"總高 {self.V('H')} = {self.V('h_up')} 上腹 + {self.V('h_band')} 棱帶 "
                f"+ {self.V('h_dn')} 下腹 + {self.V('h_foot')} 圈足"
            )
        if "R_MAX" in G:
            lines.append(
                f"直徑：Ø{self.L('R_MAX')} 最大徑 · Ø{self.L('R_RIM_OUT')} 口沿外 "
                f"· Ø{self.L('R_RIM_IN')} 口沿內／圈足 · Ø{self.L('R_CAV2')} 內腔底"
            )
        lines.append("正 / 側 / 俯三視圖共用同一組 SPEC，同一特徵只標一個值")
        return lines

    # ---------- 序列化 ----------
    @classmethod
    def from_json(cls, path: str) -> "Spec":
        """兼容两种输入：扁平 spec 文件，或完整 config（spec 嵌在 cfg['spec']）。"""
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        d = raw.get("spec", raw)
        return cls(anchor_name=d.get("anchor_name", "内径"),
                   anchor_mm=float(d["anchor_mm"]),
                   anchor_px=float(d["anchor_px"]),
                   geom={k: float(v) for k, v in d["geom"].items()})

    def to_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"anchor_name": self.anchor_name, "anchor_mm": self.anchor_mm,
                       "anchor_px": self.anchor_px, "geom": self.geom},
                      f, ensure_ascii=False, indent=2)
