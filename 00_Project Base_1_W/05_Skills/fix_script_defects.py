# -*- coding: utf-8 -*-
"""
通用剧本无损备份与精确补丁工具（开源模板版）

用法：
  1. 将待修订的剧本放在 02_Script_1_W/script_raw.md（或通过 --script 指定）
  2. 准备 JSON 补丁列表（每条含 label / old / new），运行：
       python "00_Project Base_1_W/05_Skills/fix_script_defects.py" --patches patches.example.json
  3. 特性：
     - 首次运行自动创建 *_orig_backup.md 无损原稿备份
     - 强制 exact-1-match 断言（防止误替换 0 次或多次）
     - 自动输出逐条对照的 Markdown 修订日志
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def apply_patches(script_path: Path, patches_path: Path, changelog_path: Path, dry_run: bool = False) -> None:
    if not script_path.exists():
        raise FileNotFoundError(f"未找到剧本文件：{script_path}")
    if not patches_path.exists():
        raise FileNotFoundError(f"未找到补丁规则文件：{patches_path}")

    backup_path = script_path.with_name(f"{script_path.stem}_orig_backup{script_path.suffix}")
    if not backup_path.exists() and not dry_run:
        shutil.copy2(script_path, backup_path)
        print(f"已创建无损原稿备份：{backup_path.name}")

    base_src = backup_path if backup_path.exists() else script_path
    text = base_src.read_text(encoding="utf-8")
    patches = json.loads(patches_path.read_text(encoding="utf-8"))

    applied: list[tuple[str, str, str]] = []
    for item in patches:
        label = item["label"]
        old = item["old"]
        new = item["new"]
        cnt = text.count(old)
        if cnt != 1:
            raise RuntimeError(f"[{label}] 期望精确匹配 1 次，实际 {cnt} 次：{old[:60]!r}")
        text = text.replace(old, new, 1)
        applied.append((label, old.replace("\n", " / "), new.replace("\n", " / ")))

    if dry_run:
        print(f"[DRY-RUN] 校验通过，共 {len(applied)} 条补丁可精确命中 1 次。")
        return

    script_path.write_text(text, encoding="utf-8")
    lines = [
        f"# 剧本自动化修订日志（{datetime.now().strftime('%Y-%m-%d %H:%M')}）",
        "",
        f"- 源文件：`{script_path.name}`（原稿备份：`{backup_path.name}`）",
        f"- 应用补丁数：`{len(applied)}`",
        "",
        "| # | 修订项 | 原文片段 | 修订后片段 |",
        "| --- | --- | --- | --- |",
    ]
    for idx, (lbl, o, n) in enumerate(applied, start=1):
        lines.append(f"| {idx} | {lbl} | `{o[:80]}` | `{n[:80]}` |")
    changelog_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"已完成 {len(applied)} 条精确修订，日志已写入：{changelog_path}")


def main() -> None:
    ap = argparse.ArgumentParser(description="剧本无损备份与精确补丁引擎")
    ap.add_argument("--script", type=Path, default=ROOT / "02_Script_1_W" / "script_template.example.md")
    ap.add_argument("--patches", type=Path, required=True, help="JSON 补丁列表路径")
    ap.add_argument("--changelog", type=Path, default=ROOT / "02_Script_1_W" / "revision_changelog.md")
    ap.add_argument("--dry-run", action="store_true", help="仅校验匹配次数，不写入文件")
    args = ap.parse_args()
    apply_patches(args.script, args.patches, args.changelog, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
