#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/make_page.py — 出「单文件 · 零外链 · 断网可开」的实体可旋转页

一页之内：拖拽旋转 / 滚轮缩放 / 正·侧·俯·自由四机位 / 实体·线框·剖切三态 /
分区显隐（身筒·盖·口·耳梁绳·流·印钉；盖含钮与颈，可单独取掉看口）/ 26 项比例表 / 自检面板。

零外链口径沿用本仓 third_party/zhiqi_core/page.py 的做法：three.js 直接文本内嵌，
数据一律内联成 JSON，页面里没有任何 http(s) 资源引用。
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "out", "bore")
THREE = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")

TPL = r"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#f6f5f2;--card:#fff;--ink:#23262b;--sub:#6f6a62;--line:#e4e0d8;--acc:#8c4a32}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
header{padding:14px 18px 6px;max-width:1240px;margin:0 auto}
h1{font-size:19px;margin:0 0 4px;font-weight:700;letter-spacing:.3px}
header p{margin:0;color:var(--sub);font-size:12px;line-height:1.6}
.main{max-width:1240px;margin:0 auto;padding:0 14px 22px;display:grid;
grid-template-columns:1fr 306px;gap:14px}
@media(max-width:900px){.main{grid-template-columns:1fr}}
.stage{position:relative;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
canvas{display:block;width:100%;height:600px;touch-action:none;cursor:grab}
@media(max-width:900px){canvas{height:440px}}
.tag{position:absolute;left:12px;top:10px;font-size:11px;color:var(--sub);letter-spacing:.6px}
.hint{position:absolute;right:12px;bottom:10px;font-size:11px;color:#a8a29a}
aside{display:flex;flex-direction:column;gap:12px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:11px 12px}
.panel h2{font-size:12px;margin:0 0 8px;color:var(--sub);font-weight:600;letter-spacing:1px}
.row{display:flex;flex-wrap:wrap;gap:6px}
button{font:inherit;font-size:12px;padding:5px 10px;border:1px solid var(--line);background:#fbfaf8;
color:var(--ink);border-radius:6px;cursor:pointer}
button:hover{border-color:#c9c2b6}
button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
table{width:100%;border-collapse:collapse;font-size:11.5px}
td{padding:2.5px 0;border-bottom:1px dotted #ece8e0;color:#4a463f}
td:last-child{text-align:right;font-variant-numeric:tabular-nums;color:var(--ink)}
.k{color:var(--sub)}
#qc{font-size:11.5px;line-height:1.85;color:#4a463f}
#qc b{font-weight:600;color:var(--ink)}
</style></head><body>
<header>
  <h1>__TITLE__</h1>
  <p>__SUB__</p>
</header>
<div class="main">
  <div class="stage">
    <canvas id="cv"></canvas>
    <div class="tag" id="tag">自由视角</div>
    <div class="hint">拖拽旋转 · 滚轮缩放 · 双击复位</div>
  </div>
  <aside>
    <div class="panel"><h2>机位</h2><div class="row" id="cams"></div></div>
    <div class="panel"><h2>显示</h2><div class="row" id="modes"></div></div>
    <div class="panel"><h2>分区</h2><div class="row" id="parts"></div></div>
    <div class="panel"><h2>比例（1U = 12 mm）</h2><table id="tbl"></table></div>
    <div class="panel"><h2>自检</h2><div id="qc"></div></div>
  </aside>
</div>
<script>__THREE__</script>
<script>
const DATA = __DATA__;
const cv = document.getElementById('cv');
const renderer = new THREE.WebGLRenderer({canvas: cv, antialias: true, preserveDrawingBuffer: true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.localClippingEnabled = true;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf6f5f2);
const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 400);
scene.add(new THREE.AmbientLight(0xffffff, 0.64));
const k1 = new THREE.DirectionalLight(0xfff6ea, 0.62); k1.position.set(-8, 14, 9); scene.add(k1);
const k2 = new THREE.DirectionalLight(0xdfe9f5, 0.26); k2.position.set(9, 5, -7); scene.add(k2);
// 内腔专光：一盏点在**腔口内侧**（y=7.30，口沿 7.60 之下）的灯。
// 放在腔内是唯一不漏光的位置——放外面必然连提梁上的绳一起照白；
// distance=2.8 + decay=2 让它在腔壁之外自然熄掉。盖取下才点亮。
const inLamp = new THREE.PointLight(0xfff2e0, 0.0, 3.6, 1.7);
inLamp.position.set(0, 7.30, 0);
scene.add(inLamp);
const grp = new THREE.Group(); scene.add(grp);

const CLIP = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0.0);
let mode = 'solid';
const meshes = [];
DATA.groups.forEach((g, gi) => {
  const pos = [];
  const colr = [];
  g.F.forEach(f => f.forEach(i => {
    const v = g.V[i]; pos.push(v[0], v[1], v[2]);
    const a = g.AO ? g.AO[i] : 1.0; colr.push(a, a, a);
  }));
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colr, 3));
  geo.computeVertexNormals();
  const col = new THREE.Color(g.color);
  const mat = new THREE.MeshStandardMaterial({color: col, vertexColors: true,
    roughness: 0.94, metalness: 0.0,
    side: THREE.DoubleSide, flatShading: false, clippingPlanes: [], clipShadows: false});
  const m = new THREE.Mesh(geo, mat); m.userData.gi = gi; m.userData.cat = g.cat;
  grp.add(m); meshes.push(m);
});
// 印面铭文：canvas 贴片 —— 几何做不出五字阴文，碑形边框线与「般若自在燒」在这里落
(function(){
  const P = DATA.seal, D = P.d;
  const cv = document.createElement('canvas');
  cv.width = 512; cv.height = 1536;
  const c = cv.getContext('2d');
  const w = 512, h = 1536;
  c.strokeStyle = 'rgba(64,60,54,0.90)'; c.lineWidth = 7;
  c.beginPath();
  c.moveTo(24, h-24); c.lineTo(24, w/2-24);
  c.arc(w/2, w/2-24, w/2 - 24, Math.PI, 0);
  c.lineTo(w-24, h-24); c.closePath(); c.stroke();
  const txt = '\u822c\u82e5\u81ea\u5728\u71d2';
  c.fillStyle = 'rgba(44,42,38,0.94)';
  c.font = '600 142px "Songti SC","SimSun","Noto Serif CJK SC",serif';
  c.textAlign = 'center'; c.textBaseline = 'middle';
  const n = txt.length, top = 300, bot = h - 190, step = (bot - top) / n;
  for (let i = 0; i < n; i++) c.fillText(txt[i], w/2, top + step*(i+0.5));
  const tex = new THREE.CanvasTexture(cv);
  const g2 = new THREE.PlaneGeometry(P.w*0.995, P.h*0.995);
  const m2 = new THREE.MeshStandardMaterial({map: tex, transparent: true, roughness: 0.96,
    metalness: 0.0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3});
  const plane = new THREE.Mesh(g2, m2);
  plane.position.set(P.x, P.y, D/2 + 0.0215);
  plane.userData.gi = -1; plane.userData.cat = '\u5370';
  grp.add(plane); meshes.push(plane);
})();
// 包围盒 → 相机
const bb = new THREE.Box3().setFromObject(grp);
const ctr = bb.getCenter(new THREE.Vector3());
const size = bb.getSize(new THREE.Vector3());
const R0 = Math.max(size.x, size.y, size.z) * 1.9;
grp.position.sub(ctr);

let yaw = 0.62, pitch = 0.18, dist = R0 * 1.06;
function apply() {
  const cx = Math.cos(pitch) * Math.sin(yaw), cy = Math.sin(pitch), cz = Math.cos(pitch) * Math.cos(yaw);
  camera.position.set(cx * dist, cy * dist, cz * dist);
  camera.up.set(0, 1, 0); camera.lookAt(0, 0, 0);
}
apply();

let drag = false, px = 0, py = 0;
cv.addEventListener('pointerdown', e => { drag = true; px = e.clientX; py = e.clientY; cv.style.cursor = 'grabbing'; });
addEventListener('pointerup', () => { drag = false; cv.style.cursor = 'grab'; });
addEventListener('pointermove', e => {
  if (!drag) return;
  yaw -= (e.clientX - px) * 0.0075; pitch += (e.clientY - py) * 0.0065;
  pitch = Math.max(-1.35, Math.min(1.35, pitch)); px = e.clientX; py = e.clientY; apply();
});
cv.addEventListener('wheel', e => { e.preventDefault(); dist *= (1 + Math.sign(e.deltaY) * 0.07); dist = Math.max(R0 * 0.45, Math.min(R0 * 3.2, dist)); apply(); }, {passive: false});
cv.addEventListener('dblclick', () => { yaw = 0.62; pitch = 0.18; dist = R0 * 1.06; apply(); });

// ---- 控件 ----
const CAMS = [['正视', 0, 0], ['侧视', Math.PI / 2, 0], ['俯视', 0, 1.5], ['腔视', 0.30, 0.92], ['自由', 0.62, 0.18]];
const camsEl = document.getElementById('cams');
CAMS.forEach(([n, y, p], i) => {
  const b = document.createElement('button'); b.textContent = n; if (i === 3) b.classList.add('on');
  b.onclick = () => { yaw = y; pitch = p; apply(); document.getElementById('tag').textContent = n + '视角';
    camsEl.querySelectorAll('button').forEach(x => x.classList.remove('on')); b.classList.add('on'); };
  camsEl.appendChild(b);
});
const MODES = [['实体', 'solid'], ['线框', 'wire'], ['剖切', 'cut']];
const modesEl = document.getElementById('modes');
function setMode(m) {
  mode = m;
  meshes.forEach(o => {
    o.material.wireframe = (m === 'wire');
    o.material.clippingPlanes = (m === 'cut') ? [CLIP] : [];
    o.material.needsUpdate = true;
  });
  modesEl.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.m === m));
}
MODES.forEach(([n, m], i) => {
  const b = document.createElement('button'); b.textContent = n; b.dataset.m = m; if (i === 0) b.classList.add('on');
  b.onclick = () => setMode(m); modesEl.appendChild(b);
});
const CATS = [['身筒', ['body']], ['盖', ['lid']], ['口', ['neck']], ['耳梁绳', ['bail']], ['流', ['spout']], ['印钉', ['seal']]];
const partsEl = document.getElementById('parts');
const vis = {};
DATA.groups.forEach(g => vis[g.cat] = true);
CATS.forEach(([n, cs]) => {
  const b = document.createElement('button'); b.textContent = n; b.classList.add('on');
  b.onclick = () => {
    const on = !b.classList.contains('on'); b.classList.toggle('on', on);
    cs.forEach(c => vis[c] = on);
    meshes.forEach(o => o.visible = vis[o.userData.cat]);
    const open = !vis['lid'];                     // 盖取下 → 点亮口腔
    inLamp.intensity  = open ? 3.4 : 0.0;
  };
  partsEl.appendChild(b);
});
const tbl = document.getElementById('tbl');
DATA.table.forEach(([k, v]) => {
  const tr = document.createElement('tr');
  tr.innerHTML = `<td class="k">${k}</td><td>${v}</td>`; tbl.appendChild(tr);
});

function resize() {
  const w = cv.clientWidth, h = cv.clientHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

// 自检
let V = 0, F = 0;
DATA.groups.forEach(g => { V += g.V.length; F += g.F.length; });
const ext = Array.from(document.querySelectorAll('[src],[href]'))
    .filter(e => /^(https?:)?\/\//.test(e.getAttribute('src') || e.getAttribute('href') || '')).length;
document.getElementById('qc').innerHTML =
  `<b>${DATA.groups.length}</b> 组实体 · <b>${V}</b> 顶点 · <b>${F}</b> 面<br>` +
  `外部引用 <b>${ext}</b> 处（应为 0）<br>` +
  `three.js <b>${THREE.REVISION}</b> 已内联 · 断网可开`;

(function loop() { requestAnimationFrame(loop); renderer.render(scene, camera); })();
</script></body></html>"""


def main():
    model = json.load(open(os.path.join(HERE, "bore_model.json"), encoding="utf-8"))
    cat = {"身筒": "body", "盖": "lid", "钮": "lid", "颈": "lid", "口": "neck", "耳": "bail",
           "梁": "bail", "绳": "bail", "流": "spout", "印": "seal", "钉": "seal"}
    groups = []
    for g in model["groups"]:
        groups.append({
            "name": g["name"], "cat": cat.get(g["name"], "body"), "color": g["color"],
            "V": [[round(c, 4) for c in v] for v in g["V"]],
            "F": [list(f) for f in g["F"]],
            "AO": [round(x, 3) for x in g.get("AO", [])],
        })
    # 比例表一律从 params 现算，禁止硬编码 —— 几何一改，表必须跟着改
    P = model.get("params", {})
    def g_(k, d):
        return P.get(k, d)
    W_ = g_("W", 10.0)
    turns = g_("rope_len", 8.5) / g_("rope_pitch", 0.2835)
    _ang = math.radians(g_("sp_ang", 36.0))
    prot = (g_("sp_tip_x", 6.52) - W_ / 2) / math.cos(_ang)
    tot_h = g_("bail_head_cy", 9.35) + g_("bail_leg_x", 3.98) + g_("bail_r", 0.30)
    table = [
        ["体宽 / 深", f'{W_:.3f} / {W_ * g_("ratio_dz", 0.911):.3f}'],
        ["身高（至檐口）", f'{g_("y_eave", 6.176):.3f}'],
        ["平台高 / 宽", f'{g_("y_platform", 7.552):.3f} / {2 * g_("a_platform", 2.52):.3f}'],
        ["盖（圆盘 φ）", f'{2 * g_("lid_r", 2.06):.3f} · 台阶 φ{2 * g_("lid_step_r", 1.42):.3f}'],
        ["钮 φ / 心高", f'{2 * g_("knob_r", 0.44):.3f} / {g_("y_knob_c", 8.02):.3f}'],
        ["耳心 / 板宽", f'±{g_("ear_x", 3.98):.3f} / {g_("ear_w", 1.56):.2f}'],
        ["耳孔 / 板厚", f'{g_("ear_hole_w", 0):.2f} × {g_("ear_hole_h", 0):.2f} / {g_("ear_t", 0.80):.2f}'],
        ["提梁", f'拱门 腿±{g_("bail_leg_x", 3.98):.2f} · 杆 φ{2 * g_("bail_r", 0.30):.2f}'],
        ["绳圈 / 螺距", f'{turns:.0f} / {g_("rope_pitch", 0.2835):.3f}'],
        ["流轴 / 露长", f'{g_("sp_ang", 36.0):.0f}° / {prot:.3f}'],
        ["总高（含梁）", f'{tot_h:.3f}'],
    ]
    seal = {"x": P.get("seal_x", -2.206), "y": P.get("seal_y", 3.761),
            "w": P.get("seal_w", 1.050), "h": P.get("seal_h", 3.067),
            "d": P.get("W", 10.0) * P.get("ratio_dz", 0.911)}
    data = json.dumps({"groups": groups, "table": table, "seal": seal}, ensure_ascii=False, separators=(",", ":"))
    three = open(THREE, encoding="utf-8").read()
    html = (TPL.replace("__TITLE__", "般若自在燒壺 · 提梁方圓版 —— 实体复刻")
               .replace("__SUB__", "制器尚象 · 矢量复刻工具链（vector-replica-kit）· 单文件零外链 · "
                                   "几何由 examples/bore/build.py 单源生成")
               .replace("__THREE__", three)
               .replace("__DATA__", data))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "般若自在燒壺_提梁方圓版_可旋转实体.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    # 零外链自检（w3.org 为 XML 命名空间，不算真外链）
    body = re.sub(r"http://www\.w3\.org/[^\"']*", "", html)
    refs = re.findall(r"(?:src|href)\s*=\s*[\"'](https?:)?//[^\"']+", body)
    print(json.dumps({"path": path, "bytes": len(html.encode()),
                      "real_external": len(refs), "offline": len(refs) == 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()