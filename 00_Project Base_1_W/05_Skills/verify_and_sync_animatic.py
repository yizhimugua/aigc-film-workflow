# -*- coding: utf-8 -*-
"""校验 v1.1 剧本零告警并重建 SRT、600s 混音轨与 600s 动态预演 MP4。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
data = json.loads((ROOT / "00_Project Base_1_W" / "07_分镜表" / "shots_153.json").read_text(encoding="utf-8"))
flags = [(s["shot_code"], s["audit_flags"]) for s in data["shots"] if s["audit_flags"]]
print("TOTAL_AUDIT_FLAGS:", len(flags))
for c, fl in flags:
    print("  FLAG:", c, fl)
assert len(flags) == 0, f"仍有未清零告警: {flags}"

for sid in (63, 64, 131, 149, 150):
    s = data["shots"][sid - 1]
    print(f"{s['shot_code']} | {s['shot_size']} | {s['duration_sec']}s | nar={bool(s['has_narration'])}({s['narration_level']})")
    print(f"  vis: {s['visual'][:68]}")
    print(f"  dlg: {s['dialogue']}")
    if s["narration_text"]:
        print(f"  nar: {s['narration_text']}")

sys.path.insert(0, str(ROOT / "10_Deliverables_W"))
import build_deliverables as bd
bd.build_srt()
wav = bd.build_full_600s_audio()
bd.build_full_600s_animatic(wav)
mp4 = ROOT / "10_Deliverables_W" / "Guizhou_of_Love_Full_600s_Animatic_1080p.mp4"
print(f"VERIFIED_ANIMATIC: {mp4.name} ({mp4.stat().st_size / (1024*1024):.2f} MB)")
