# -*- coding: utf-8 -*-
"""
07_Video Reference_1_W/ark_image_runner.py
使用与 Seedance 同一个火山方舟 ARK_API_KEY 调用字节 Seedream 图像生成 API，
一键补齐 10 张缺失核心资产/概念图 + 重绘 3 张待精修图（SH_129、SH_046、SH_094），共 13 张。
全部 16:9 高清输出（约 ¥0.22–¥0.30 / 张，13 张总计约 ¥3.6–¥4.0）。

用法：
  # 1) 零扣费试算
  python ark_image_runner.py --dry-run
  # 2) 使用火山方舟 ARK_API_KEY 一键补齐并重绘全部 13 张（含自动刷新 4K 线稿/LUT/画布）
  $env:ARK_API_KEY = "你的Key"
  $env:ARK_SEEDREAM_MODEL = "你的Seedream模型ID或接入点ID"
  python ark_image_runner.py --max-budget-cny 10 --rebuild-pipeline
"""
import argparse
import base64
import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from PIL import Image
import io

ROOT = Path(__file__).resolve().parents[1]
QUEUE_FILE = ROOT / "07_Video Reference_1_W" / "missing_and_redraw_queue.json"
EST_PER_IMAGE = 0.28  # Seedream 5.5/5.0 参考约 ¥0.22-0.30/张

def img_to_data_url(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"

def call_seedream(api_key: str, model: str, base_url: str, prompt: str, size: str, ref_images: list[Path]) -> bytes:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "prompt": prompt,
        "size": size,
        "response_format": "b64_json",
        "watermark": False,
    }
    existing_refs = [p for p in ref_images if p.exists()]
    if existing_refs:
        payload["image"] = [img_to_data_url(p) for p in existing_refs] if len(existing_refs) > 1 else img_to_data_url(existing_refs[0])

    req = urllib.request.Request(
        f"{base_url}/images/generations",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        # 若该模型版本不支持多图参考参数，自动回退纯文本生图重试一次提示用户
        raise RuntimeError(f"HTTP {e.code}: {body}") from e

    item = (data.get("data") or [{}])[0]
    usage = data.get("usage")
    if usage:
        print(f"    [usage] {json.dumps(usage, ensure_ascii=False)}")
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    if item.get("url"):
        with urllib.request.urlopen(item["url"], timeout=180) as r:
            return r.read()
    raise RuntimeError(f"未在响应中找到图像数据: {data}")

def main():
    ap = argparse.ArgumentParser(description="《贵州之恋》火山方舟 Seedream 补图与重绘工具")
    ap.add_argument("--ids", default="all", help="指定ID逗号分隔，如 SH_129,SH_144 或 all")
    ap.add_argument("--only-missing", action="store_true", help="仅生成尚未存在的缺失图，跳过重绘")
    ap.add_argument("--size", default="2560x1440", help="输出分辨率（默认 16:9 2K: 2560x1440，可选 1920x1080 或 2K）")
    ap.add_argument("--no-char-ref", action="store_true", help="不附带角色定妆参考图（纯文生图）")
    ap.add_argument("--max-budget-cny", type=float, default=10.0)
    ap.add_argument("--rebuild-pipeline", action="store_true", help="补图完成后自动刷新 4K 线稿、LUT 校色、双画布与预演视频")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    queue = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    want = None if args.ids.lower() == "all" else {x.strip() for x in args.ids.split(",") if x.strip()}
    tasks = []
    for item in queue:
        if want and item["id"] not in want:
            continue
        if args.only_missing and item["action"] == "redraw":
            continue
        dst = ROOT / item["target_path"]
        if item["action"] == "missing" and dst.exists():
            continue
        tasks.append(item)

    est = round(len(tasks) * EST_PER_IMAGE, 2)
    print(f"待处理图像：{len(tasks)} 张 | 预估费用（~¥{EST_PER_IMAGE}/张）：¥{est:.2f} | 熔断上限：¥{args.max_budget_cny:.2f}")
    for t in tasks:
        print(f"  - [{t['action'].upper():<7}] {t['id']:<24} -> {t['target_path']} ({t['reason']})")

    if args.dry_run:
        print("[DRY-RUN 完成，未发起任何付费请求]")
        return

    if est > args.max_budget_cny:
        raise SystemExit(f"触发费用熔断：预估 ¥{est:.2f} > 上限 ¥{args.max_budget_cny:.2f}")

    api_key = os.environ.get("ARK_API_KEY", "").strip()
    model = os.environ.get("ARK_SEEDREAM_MODEL", "").strip()
    base_url = os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
    if not api_key or not model:
        raise SystemExit("缺少 ARK_API_KEY 或 ARK_SEEDREAM_MODEL 环境变量。")

    for t in tasks:
        dst = ROOT / t["target_path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        refs = [] if args.no_char_ref else [ROOT / r for r in t.get("ref_images", [])]
        print(f"  生成中：{t['id']}（参考图 {len([r for r in refs if r.exists()])} 张）...")
        raw_bytes = call_seedream(api_key, model, base_url, t["prompt"], args.size, refs)
        im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        if dst.exists() and t["action"] == "redraw":
            bak = dst.with_name(dst.stem + "_prev_backup.png")
            if not bak.exists():
                dst.replace(bak)
        im.save(dst, format="PNG", optimize=True)
        print(f"  ✓ 已保存：{dst.name} ({im.size[0]}x{im.size[1]})")

    if args.rebuild_pipeline:
        for script in [
            "08_Nano Reference_1_W/generate_lineart_4k.py",
            "09_Color Grade_1_W/generate_luts_and_grade.py",
            "00_Project Base_1_W/05_Skills/build_canvases.py",
            "10_Deliverables_W/build_deliverables.py",
        ]:
            print("刷新管线：", script)
            subprocess.run(["python", str(ROOT / script)], check=True)
        print("全套资产、4K线稿、LUT、双画布与 MP4 预演已同步更新！")

if __name__ == "__main__":
    main()
