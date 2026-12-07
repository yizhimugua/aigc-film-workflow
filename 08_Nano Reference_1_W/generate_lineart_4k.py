# -*- coding: utf-8 -*-
"""
08_Nano Reference_1_W/generate_lineart_4k.py
复刻 ROAYER 04:55 “8号 香蕉概念图（线稿·4K）”：
将 07_Video Reference_1_W 的电影概念图与 05_3D Blender_1_W 的 3D 白模图
提取为 4K (3840x2160) 精细电影分镜结构线稿 PNG，可直接作为 ControlNet / Nano Banana / Seedance 结构参考。
"""
import cv2
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "08_Nano Reference_1_W" / "lineart_4k"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def extract_clean_lineart_4k(src: Path, dst: Path, is_whitebox: bool = False):
    data = np.fromfile(str(src), dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        print("Skip unreadable:", src)
        return
    # 升采样至 4K 16:9 (3840x2160) 保持居中裁切无拉伸
    th, tw = 2160, 3840
    h, w = img.shape[:2]
    scale = max(tw / w, th / h)
    nw, nh = int(round(w * scale)), int(round(h * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_CUBIC)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    crop = resized[y0:y0 + th, x0:x0 + tw]

    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    # 柔化噪点保留建筑/衣褶边缘
    small = cv2.resize(gray, (1920, 1080), interpolation=cv2.INTER_AREA)
    smooth = cv2.bilateralFilter(small, d=7, sigmaColor=42, sigmaSpace=42)
    # XDoG 风格铅笔/墨线提取（比纯 Canny 更具电影分镜层次）
    g1 = cv2.GaussianBlur(smooth.astype(np.float32), (0, 0), 1.0)
    g2 = cv2.GaussianBlur(smooth.astype(np.float32), (0, 0), 2.1 if not is_whitebox else 1.8)
    dog = g1 - 0.965 * g2
    xdog = np.where(dog >= 0, 255.0, 255.0 * (1.0 + np.tanh(0.45 * dog))).clip(0, 255).astype(np.uint8)

    # 叠加强结构边缘
    edges = cv2.Canny(smooth, 38 if not is_whitebox else 22, 115 if not is_whitebox else 72)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
    combined = np.minimum(xdog, 255 - (edges * 0.72).astype(np.uint8))

    # 轻微暖纸底色 (#F7F4EE) + 深炭墨线，审美高级不刺眼
    out_small = np.stack([
        (combined * (238 / 255.0)).clip(0, 255),
        (combined * (244 / 255.0)).clip(0, 255),
        (combined * (247 / 255.0)).clip(0, 255),
    ], axis=-1).astype(np.uint8)
    out_4k = cv2.resize(out_small, (tw, th), interpolation=cv2.INTER_CUBIC)

    ok, buf = cv2.imencode(".png", out_4k, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    if ok:
        buf.tofile(str(dst))
        print(f"4K Lineart saved: {dst.name} ({tw}x{th})")


def main():
    count = 0
    ref_dir = ROOT / "07_Video Reference_1_W" / "images"
    for p in sorted(ref_dir.glob("*.png")):
        extract_clean_lineart_4k(p, OUT_DIR / f"line4k_{p.stem}.png", is_whitebox=False)
        count += 1
    wb_dir = ROOT / "05_3D Blender_1_W" / "renders"
    for p in sorted(wb_dir.glob("wb_*.png")):
        if "TOP_" in p.name:
            continue
        extract_clean_lineart_4k(p, OUT_DIR / f"line4k_{p.stem}.png", is_whitebox=True)
        count += 1
    print(f"TOTAL 4K LINEART GENERATED: {count}")


if __name__ == "__main__":
    main()
