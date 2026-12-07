# -*- coding: utf-8 -*-
"""
06_Seedance Prompt_1_W/cloud_video_runner.py
云端 AI 视频模型批量调度器（支持火山方舟 Seedance API & MiniMax 海螺 Hailuo API）
安全特性：
  - 绝不硬编码任何 API Key，仅从当前进程环境变量读取
  - 支持 --dry-run 免费估算费用并检查输入文件，零扣费
  - 支持 --max-budget-cny 费用上限熔断，超额立即停止
  - 支持断点续传（已存在的 Seedance_Clips/shot_XXX.mp4 自动跳过）
  - 自动挂载 07_Video Reference_1_W 概念图作图生视频 (I2V) 首帧参考

用法示例：
  # 1) 零扣费试算黄金 5 镜费用
  python cloud_video_runner.py --provider seedance --shots 1,2,53,94,144 --dry-run
  # 2) 实跑火山方舟 Seedance（需先充值并设置 $env:ARK_API_KEY 与 $env:ARK_SEEDANCE_MODEL）
  python cloud_video_runner.py --provider seedance --shots 1,2,53,94,144 --max-budget-cny 50
  # 3) 实跑 MiniMax 海螺 Hailuo（需先充值并设置 $env:MINIMAX_API_KEY）
  python cloud_video_runner.py --provider minimax --shots 1,2,53,94,144 --max-budget-cny 50
"""
import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS_FILE = ROOT / "06_Seedance Prompt_1_W" / "all_153_prompts.json"
CLIPS_DIR = ROOT / "06_Seedance Prompt_1_W" / "Seedance_Clips"
LOG_FILE = ROOT / "06_Seedance Prompt_1_W" / "generation_ledger.json"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)

# 估算单价（仅供参考，用于熔断保护，实际以平台官方扣费账单为准）
EST_RATE = {
    "seedance_1080p_per_sec": 1.85,
    "seedance_720p_per_sec": 1.52,   # Seedance 2.5 旗舰 @70元/M tokens (~21.6k tok/s ≈ ¥1.51/s)
    "seedance_480p_per_sec": 0.68,
    "minimax_1080p_per_clip": 3.00,
    "minimax_768p_per_clip": 1.00,
}

def seedance_price_per_m_tokens(model_id: str) -> float:
    ml = model_id.lower()
    if "2-5-flash" in ml:
        return 46.0
    if "2-5" in ml:
        return 70.0
    return 51.0


def img_to_data_url(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def http_json(url: str, headers: dict, payload: dict | None = None, method: str | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method or ("POST" if data else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from {url}: {body}") from e


def download_file(url: str, dest: Path):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=300) as resp:
        dest.write_bytes(resp.read())


def run_seedance_ark(shot: dict, resolution: str, first_frame: Path | None, out_mp4: Path, dur_override: int = 0):
    api_key = os.environ.get("ARK_API_KEY", "").strip()
    model_id = os.environ.get("ARK_SEEDANCE_MODEL", "").strip()
    if not api_key or not model_id:
        raise SystemExit(
            "缺少环境变量 ARK_API_KEY 或 ARK_SEEDANCE_MODEL。\n"
            "请先在火山方舟充值（https://console.volcengine.com/finance/recharge）并创建 API Key 后设置环境变量。"
        )
    base_url = os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    dur = dur_override if dur_override > 0 else max(4, min(5, int(shot["duration_sec"])))
    content = [{"type": "text", "text": shot["cloud_api_prompt"]}]
    if first_frame and first_frame.exists():
        content.append({"type": "image_url", "image_url": {"url": img_to_data_url(first_frame)}, "role": "first_frame"})

    body = {
        "model": model_id,
        "content": content,
        "resolution": resolution,
        "duration": dur,
        "watermark": False,
    }
    if not (first_frame and first_frame.exists()):
        body["ratio"] = "16:9"
    task = http_json(f"{base_url}/contents/generations/tasks", headers, body)
    task_id = task.get("id")
    if not task_id:
        raise RuntimeError(f"未返回 task id: {task}")
    print(f"  [Seedance] SH_{shot['shot_id']:03d} ({resolution}, {dur}s, ref={first_frame.name if first_frame else 'none'}) 已提交任务 {task_id}，等待渲染...", flush=True)

    price_m = seedance_price_per_m_tokens(model_id)
    for poll_i in range(240):
        time.sleep(5)
        st = http_json(f"{base_url}/contents/generations/tasks/{task_id}", headers)
        status = st.get("status", "")
        if poll_i % 6 == 0 and status not in ("succeeded", "failed", "canceled", "expired"):
            print(f"    ... [{poll_i*5}s] status={status}", flush=True)
        if status == "succeeded":
            video_url = (st.get("content") or {}).get("video_url")
            usage = st.get("usage") or {}
            if not video_url:
                raise RuntimeError(f"任务成功但未找到 video_url: {st}")
            download_file(video_url, out_mp4)
            tokens = usage.get("completion_tokens") or usage.get("total_tokens") or 0
            actual_cny = round(tokens * price_m / 1e6, 3)
            print(f"  [Seedance] 完成! model={model_id} res={resolution} dur={dur}s usage={usage} real_est=¥{actual_cny:.3f} (@{price_m:.0f}元/M)", flush=True)
            return {"task_id": task_id, "status": "succeeded", "model": model_id, "resolution": resolution, "duration": dur, "usage": usage, "actual_est_cny": actual_cny, "file": str(out_mp4)}
        if status in ("failed", "canceled", "expired"):
            raise RuntimeError(f"Seedance 任务失败 ({status}): {st}")
    raise TimeoutError(f"Seedance 任务超时: {task_id}")


def run_minimax_hailuo(shot: dict, resolution: str, first_frame: Path | None, out_mp4: Path):
    api_key = os.environ.get("MINIMAX_API_KEY", "").strip()
    if not api_key:
        raise SystemExit(
            "缺少环境变量 MINIMAX_API_KEY。\n"
            "请先在 MiniMax 开放平台充值（https://platform.minimaxi.com/user-center/payment/balance）并获取 API Key。"
        )
    model = os.environ.get("MINIMAX_VIDEO_MODEL", "MiniMax-Hailuo-02")
    base_url = os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1").rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    payload = {
        "model": model,
        "prompt": shot["cloud_api_prompt"],
        "duration": 6,
        "resolution": "1080P" if resolution == "1080p" else "768P",
        "prompt_optimizer": False,
    }
    if first_frame and first_frame.exists():
        payload["first_frame_image"] = img_to_data_url(first_frame)

    resp = http_json(f"{base_url}/video_generation", headers, payload)
    task_id = resp.get("task_id")
    if not task_id:
        raise RuntimeError(f"MiniMax 未返回 task_id: {resp}")
    print(f"  [MiniMax] SH_{shot['shot_id']:03d} 已提交任务 {task_id}，等待渲染...")

    for _ in range(180):
        time.sleep(5)
        st = http_json(f"{base_url}/query/video_generation?task_id={task_id}", headers)
        status = st.get("status", "")
        if status == "Success":
            file_id = st.get("file_id")
            finfo = http_json(f"{base_url}/files/retrieve?file_id={file_id}", headers)
            dl_url = (finfo.get("file") or {}).get("download_url")
            if not dl_url:
                raise RuntimeError(f"未找到 download_url: {finfo}")
            download_file(dl_url, out_mp4)
            return {"task_id": task_id, "status": "succeeded", "file": str(out_mp4)}
        if status == "Fail":
            raise RuntimeError(f"MiniMax 任务失败: {st}")
    raise TimeoutError(f"MiniMax 任务超时: {task_id}")


def parse_shot_selector(spec: str) -> set[int]:
    if spec.lower() == "all":
        return set(range(1, 154))
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        elif part:
            out.add(int(part))
    return out


def estimate_cost(provider: str, resolution: str, shot: dict, dur_override: int = 0) -> float:
    if provider == "seedance":
        ml = os.environ.get("ARK_SEEDANCE_MODEL", "").lower()
        if "2-5-flash" in ml:
            rate = {"480p": 0.44, "720p": 1.00, "1080p": 1.35}.get(resolution, 1.00)
        else:
            rate = EST_RATE.get(f"seedance_{resolution}_per_sec", 1.52)
        d = dur_override if dur_override > 0 else max(4, int(shot["duration_sec"]))
        return round(d * rate, 2)
    return EST_RATE["minimax_1080p_per_clip"] if resolution == "1080p" else EST_RATE["minimax_768p_per_clip"]


def main():
    ap = argparse.ArgumentParser(description="《贵州之恋》云端 AI 视频批量调度器")
    ap.add_argument("--provider", choices=["seedance", "minimax"], required=True)
    ap.add_argument("--resolution", choices=["480p", "720p", "1080p"], default="720p")
    ap.add_argument("--duration-override", type=int, default=0, help="强制统一单镜生成秒数（如 4）")
    ap.add_argument("--shots", default="1,2,100", help="如 1,2,100 或 1-38 或 all")
    ap.add_argument("--scene", type=int, default=0, help="按场景号 1-11 筛选（优先于 --shots）")
    ap.add_argument("--max-budget-cny", type=float, default=50.0, help="预估费用熔断上限（人民币元）")
    ap.add_argument("--overwrite", action="store_true", help="覆盖已存在的视频文件")
    ap.add_argument("--dry-run", action="store_true", help="仅预演估算费用，不发起任何付费 API 请求")
    args = ap.parse_args()

    all_shots = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    if args.scene:
        selected = [s for s in all_shots if s["scene_id"] == args.scene]
    else:
        ids = parse_shot_selector(args.shots)
        selected = [s for s in all_shots if s["shot_id"] in ids]

    pending = []
    for s in selected:
        out_mp4 = CLIPS_DIR / f"shot_{s['shot_id']:03d}.mp4"
        if out_mp4.exists() and not args.overwrite:
            continue
        pending.append(s)

    est_total = round(sum(estimate_cost(args.provider, args.resolution, s, args.duration_override) for s in pending), 2)
    print(f"引擎：{args.provider} ({args.resolution}) | 选中 {len(selected)} 镜 | 待生成 {len(pending)} 镜 | 预估 1x 费用：¥{est_total:.2f} | 熔断上限：¥{args.max_budget_cny:.2f}")

    if args.dry_run:
        for s in pending:
            ref = ROOT / s["concept_ref_image"] if s["concept_ref_image"] else None
            has_ref = "I2V首帧已就绪" if (ref and ref.exists()) else "纯T2V(建议先补07首帧)"
            print(f"  - SH_{s['shot_id']:03d} ({s['duration_sec']}s) | 预估 ¥{estimate_cost(args.provider, args.resolution, s, args.duration_override):.2f} | {has_ref}")
        print("[DRY-RUN 完成，未发起任何付费请求]")
        return

    if est_total > args.max_budget_cny:
        raise SystemExit(f"触发费用熔断：预估 ¥{est_total:.2f} 超过 --max-budget-cny ¥{args.max_budget_cny:.2f}！请缩小 --shots 或提高上限。")

    ledger = json.loads(LOG_FILE.read_text(encoding="utf-8")) if LOG_FILE.exists() else []
    spent = 0.0
    for s in pending:
        c = estimate_cost(args.provider, args.resolution, s, args.duration_override)
        if spent + c > args.max_budget_cny:
            print(f"达到熔断上限 ¥{args.max_budget_cny:.2f}，安全停止。")
            break
        out_mp4 = CLIPS_DIR / f"shot_{s['shot_id']:03d}.mp4"
        ref = ROOT / s["concept_ref_image"] if s["concept_ref_image"] else None
        if ref and not ref.exists():
            ref = None
        if args.provider == "seedance":
            res = run_seedance_ark(s, args.resolution, ref, out_mp4, dur_override=args.duration_override)
            c = res.get("actual_est_cny") or c
        else:
            res = run_minimax_hailuo(s, args.resolution, ref, out_mp4)
        spent = round(spent + c, 3)
        ledger.append({"shot_id": s["shot_id"], "provider": args.provider, "est_cny": c, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), **res})
        LOG_FILE.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  ✓ 完成 {out_mp4.name}（累计核算 ¥{spent:.3f}）", flush=True)


if __name__ == "__main__":
    main()
