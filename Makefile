CONFIG := examples/washbasin/config.json
REF ?= /data/inputs/CMP_20261211233804397_8214e8c2.png
DEER_REF ?= /data/inputs/CMP_20261210145217614_ea497b5a.jpeg
HEX_REF ?= /data/inputs/CMP_20261212022356497_fb9a9354.png
TEAPOT := examples/teapot/config.json

.PHONY: demo clean verify test unit-authoritative self-assessment audit-gate external-audit external-gate engineering-v51 gates-dashboard print-atlas zhenyan shouchi topology deer-parts skeleton lod refine-design pattern-vessel design-upgrade progress circle-limit mobius appendage junction independent teapot compare diagnose report trace audit refine redraw deer fourier structure wire3d verify-3d self-direct decision workflow-plugins ab verify-ab ai verify-ai creative verify-creative fusion verify-fusion v40 verify-v40 v41 verify-v41 v42 verify-v42 v43 verify-v43 v44 verify-v44 v45 verify-v45 v46 verify-v46 v47 verify-v47 v30 verify-v30 v31 verify-v31 v32 verify-v32 v33 verify-v33 v34 verify-v34 v35 verify-v35 snapshot restore all

demo:
	python3 src/build.py --config $(CONFIG) --out out/demo

clean:
	python3 src/build.py --config $(CONFIG) --out out/clean --no-dims

verify: demo
	python3 src/verify.py --out out/demo --config $(CONFIG)

teapot:
	python3 src/build_wireframe.py --config $(TEAPOT) --out out/teapot
	python3 src/verify.py --out out/teapot --config $(TEAPOT)

compare:
	python3 src/compare.py --ref $(REF) --out out/teapot_preview.png --heatmap out/heatmap.png

diagnose:
	python3 src/diagnose.py --ref $(REF) --out out/teapot_preview.png

report:
	python3 src/report.py --ref $(REF) --final out/teapot --config $(TEAPOT) --dest docs/REPORT.md

trace:
	python3 src/trace_lines.py --ref $(REF) --config examples/teapot/trace_config_red.json --out out/direct_red
	python3 src/verify.py --out out/direct_red --config examples/teapot/trace_config_red.json

audit:
	python3 src/audit.py --ref $(REF) --out out/direct_red_preview.png \
	    --config examples/teapot/trace_config_red.json

refine:
	python3 src/refine.py --ref $(REF) --config examples/teapot/trace_config_red.json \
	    --out out/refine_final --rounds 40
	python3 src/audit.py --ref $(REF) --out out/refine_final/refined_preview.png \
	    --config out/refine_final/refined_config.json --manifest out/refine_final/refined.manifest.json
	python3 src/verify.py --out out/refine_final/refined --config out/refine_final/refined_config.json

redraw:
	python3 src/redraw.py --source out/refine_final/refined.svg --ref $(REF) \
	    --out out/redraw_final --rounds 24
	python3 src/verify.py --out out/redraw_final/redrawn --config out/redraw_final/redrawn_config.json

test:
	python3 src/unit_authoritative.py --reuse

unit-authoritative:
	python3 src/unit_authoritative.py

self-assessment:
	python3 src/metacog_gap_scan.py

audit-gate:
	python3 src/audit_gate.py

external-audit:
	python3 src/external_bridge.py

external-gate:
	python3 src/external_gate.py

engineering-v51:
	python3 src/v51_engineering.py

gates-dashboard:
	python3 src/gate_dashboard.py

print-atlas:
	python3 src/v52_print_atlas.py

zhenyan:
	python3 src/zhenyan_cup.py
	python3 src/verify_v53_browser.py

shouchi:
	python3 src/shouchi_matte.py
	python3 src/verify_v54_browser.py

topology:
	python3 src/shouchi_topology.py
	python3 src/verify_v55_browser.py

deer-parts:
	python3 src/deer_parts.py
	python3 src/verify_v56_browser.py

skeleton:
	python3 src/deer_skeleton.py
	python3 src/verify_v57_browser.py

lod:
	python3 src/deer_lod.py
	python3 src/verify_v58_browser.py

refine-design:
	python3 src/deer_refine.py
	python3 src/verify_v59_browser.py

pattern-vessel:
	python3 src/deer_pattern.py
	python3 src/verify_v60_browser.py

design-upgrade:
	python3 src/deer_upgrade.py
	python3 src/verify_v61_browser.py

progress:
	python3 src/progress_dashboard.py

circle-limit:
	python3 src/circle_limit.py

mobius:
	python3 src/mobius_line.py

appendage:
	python3 src/appendage_line.py

junction:
	python3 src/junction_topology.py

topology-compare:
	python3 src/topology_compare.py

panel:
	python3 src/expert_panel.py

debt-clear:
	python3 src/debt_clear.py

rough-pot:
	python3 src/rough_pot.py

facet-pitcher:
	python3 src/facet_pitcher.py

facet-proportion:
	python3 src/facet_proportion.py

independent:
	python3 src/independent_track.py
	python3 src/verify_v54_browser.py

deer:
	python3 src/trace_lines.py --ref $(DEER_REF) --config examples/deer/trace_config.json --out out/deer_direct
	python3 src/audit.py --ref $(DEER_REF) --out out/deer_direct_preview.png --config examples/deer/trace_config.json
	python3 src/fillblocks.py --source out/deer_FINAL_redraw/redrawn.svg --ref $(DEER_REF) \
	    --config examples/deer/fillblock_config.json --out out/deer_增强版
	python3 src/verify.py --out out/deer_增强版 --config examples/deer/fillblock_config.json

structure:
	python3 src/structure.py --ref $(HEX_REF) \
	    --config examples/hexvessel/structure_config.json --out out/hex_结构版

self-direct:
	python3 src/self_direct.py --root . --rounds 12

wire3d:
	python3 src/build_3d_page.py --registry examples/wire3d/registry.json --out out/wire3d

verify-3d:
	python3 src/verify_3d_page.py --shots out/wire3d/shots

ab:
	python3 src/build_3d_page_ab.py --registry examples/wire3d/registry_ab.json --out out/wire3d_ab

verify-ab:
	python3 src/verify_3d_page_ab.py --shots out/wire3d_ab/shots

ai:
	python3 src/build_3d_page_ai.py --out out/ai_art

verify-ai:
	python3 src/verify_3d_page_ai.py --shots out/ai_art/shots

creative:
	python3 src/build_creative_page.py --out out/creative

verify-creative:
	python3 src/verify_creative_page.py --shots out/creative/shots

fusion:
	python3 src/build_3d_page_fusion.py --out out/fusion
	python3 src/fusion_overview.py

verify-fusion:
	python3 src/verify_fusion.py --shots out/fusion/shots

v47:
	python3 src/v47_forms.py
	python3 src/v47_downstream.py
	python3 src/build_3d_page_v47.py
	python3 src/verify_v47.py
	python3 src/verify_v47_browser.py
	python3 src/v45_report.py

verify-v47:
	python3 src/verify_v47.py
	python3 src/verify_v47_browser.py

v46:
	python3 src/v46_forms.py
	python3 src/build_3d_page_v46.py
	python3 src/verify_v46.py
	python3 src/verify_v46_browser.py
	python3 src/v45_report.py

verify-v46:
	python3 src/verify_v46.py
	python3 src/verify_v46_browser.py

v45:
	python3 src/v45_audit.py
	python3 src/verify_v45.py

verify-v45:
	python3 src/verify_v45.py

v44:
	python3 src/build_3d_page_v44.py
	python3 src/verify_v44.py
	python3 src/verify_v44_browser.py
	python3 tools/mkdocs_site.py

verify-v44:
	python3 src/verify_v44.py
	python3 src/verify_v44_browser.py

v43:
	python3 src/v43a_anchors.py
	python3 src/v40_atlas.py
	python3 src/build_3d_page_v41.py
	python3 src/v43b_dims.py
	python3 tools/mkdocs_site.py
	python3 src/verify_v43a.py
	python3 src/verify_v43b.py

verify-v43:
	python3 src/verify_v43a.py
	python3 src/verify_v43b.py

v42:
	python3 src/v42_export.py
	python3 src/v40_atlas.py
	python3 tools/mkdocs_site.py
	python3 src/verify_v42.py

verify-v42:
	python3 src/verify_v42.py

v41:
	python3 src/build_3d_page_v41.py
	python3 src/verify_v41.py

verify-v41:
	python3 src/verify_v41.py

v40:
	python3 src/v40.py
	python3 src/v40_atlas.py
	python3 tools/mkdocs_site.py
	cp out/v40/v40.manifest.json examples/v40/v40.manifest.json
	cp out/v40/v40_atlas.manifest.json examples/v40/v40_atlas.manifest.json
	python3 src/verify_v40.py

verify-v40:
	python3 src/verify_v40.py

v30:
	python3 src/v30_loop.py
	python3 src/build_3d_page_v30.py --out out/v30
	python3 src/v30_overview.py

verify-v30:
	python3 src/verify_v30.py --shots out/v30/shots

v31:
	python3 src/classical_gate.py
	python3 src/build_3d_page_v31.py --out out/v31
	python3 src/v31_overview.py

verify-v31:
	python3 src/verify_v31.py --shots out/v31/shots

v32:
	python3 src/v32_loop.py
	python3 src/build_3d_page_v32.py --out out/v32
	python3 src/v32_overview.py

verify-v32:
	python3 src/verify_v32.py --shots out/v32/shots

v33:
	python3 src/phase33.py
	python3 src/gen5_gate.py
	python3 src/build_3d_page_v33.py --out out/v33
	python3 src/v33_overview.py

verify-v33:
	python3 src/verify_v33.py --shots out/v33/shots

v34:
	python3 src/v34.py
	python3 src/v34_registry.py
	python3 src/build_3d_page_v34.py --out out/v34
	python3 src/v34_overview.py

verify-v34:
	python3 src/verify_v34.py --shots out/v34/shots

v35:
	python3 src/v35.py
	python3 src/build_3d_page_v35.py --out out/v35

verify-v35:
	python3 src/verify_v35.py --shots out/v35/shots

v36:
	python3 src/v36.py
	python3 src/build_3d_page_v36.py --out out/v36
	python3 src/v36_overview.py

verify-v36:
	python3 src/verify_v36.py --shots out/v36/shots

v37:
	python3 src/v37.py
	python3 src/build_3d_page_v37.py --out out/v37
	python3 src/v37_overview.py

verify-v37:
	python3 src/verify_v37.py --shots out/v37/shots

v38:
	python3 src/v38.py
	python3 src/build_3d_page_v38.py --out out/v38
	python3 src/v38_overview.py

verify-v38:
	python3 src/verify_v38.py --shots out/v38/shots

v39:
	python3 src/v39.py
	python3 src/build_3d_page_v39.py --out out/v39
	python3 src/v39_overview.py

verify-v39:
	python3 src/verify_v39.py --shots out/v39/shots

snapshot:
	python3 src/snapshot.py make --out /data/workspace/vector-replica-kit_v35.zip

restore:
	python3 src/snapshot.py restore --zip $(ZIP) --dest $(DEST)

decision:
	python3 src/decision_html.py --root . --out docs/decision_report.html

workflow-plugins:
	python3 src/workflow_plugins.py --root .

fourier:
	python3 -m unittest discover -s tests -p test_fourier.py
	python3 src/fourier.py --source out/refine_final/refined.svg --ref $(REF) \
	    --config examples/teapot/fourier_config.json --out out/fourier_v17 --rounds 14
	python3 src/verify.py --out out/fourier_FINAL/fourier_synth --config examples/teapot/fourier_final_config.json

all: demo clean verify teapot trace audit refine redraw fourier structure wire3d ab ai creative fusion v30 v31 v32 v33 v34 v35 v36 v37 v38 v39 v40 v41 v42 v43 v44 v45 v46 v47 unit-authoritative self-assessment audit-gate external-audit external-gate engineering-v51 gates-dashboard print-atlas zhenyan shouchi topology deer-parts skeleton lod refine-design pattern-vessel design-upgrade progress circle-limit mobius appendage junction topology-compare panel debt-clear rough-pot facet-pitcher facet-proportion independent self-direct workflow-plugins test decision
