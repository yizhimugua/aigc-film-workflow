# -*- coding: utf-8 -*-
"""
09_Color Grade_1_W/generate_luts_and_grade.py
复刻 ROAYER 07:49 “9号 校色”：
1) 生成 7 套标准 33x33x33 Adobe .cube 3D LUT（可直接导入 DaVinci Resolve / Premiere / Photoshop / FFmpeg）
   - Kodak_200T_2383_Guizhou_Master.cube（主胶片 LUT）
   - 01_Morning_Mist_WarmGold.cube（好花红/黄果树/青岩/秋收）
   - 02_Dong_Firepit_LowKey.cube（肇兴鼓楼与深夜火塘暖红低照度）
   - 03_Miao_Night_TealGold.cube（西江万家灯海冷暖对比）
   - 04_Prairie_Torch_Amber.cube（阿西里西火把节琥珀暖红）
   - 05_Fanjing_CloudSea_Gold.cube（梵净山云海与小七孔翡翠通透）
   - 06_Chishui_Danxia_WarmRust.cube（赤水丹霞与万峰林厚重暗金）
2) 对 07_Video Reference_1_W 全部概念图实际应用对应场景 LUT + 胶片微颗粒，输出：
   - graded_frames/*.png（1920x1080 电影调色成品帧）
   - comparisons/compare_*.png（左右分屏 Before / After 实测对比图）
"""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "09_Color Grade_1_W"
LUT_DIR = OUT / "luts"
GRADED_DIR = OUT / "graded_frames"
COMP_DIR = OUT / "comparisons"
for d in (LUT_DIR, GRADED_DIR, COMP_DIR):
    d.mkdir(parents=True, exist_ok=True)


def s_curve(x, contrast=1.08, toe=0.015, shoulder=0.985):
    # 柔和胶片 S 曲线（抬高极黑保留暗部层次，柔滚高光）
    mid = 0.48
    y = 1.0 / (1.0 + np.exp(-contrast * 5.2 * (x - mid)))
    y0 = 1.0 / (1.0 + np.exp(-contrast * 5.2 * (0.0 - mid)))
    y1 = 1.0 / (1.0 + np.exp(-contrast * 5.2 * (1.0 - mid)))
    y = (y - y0) / (y1 - y0)
    # 与线性混合保持自然写实不过度反差
    blend = 0.42 * y + 0.58 * x
    return toe + (shoulder - toe) * blend


def apply_grade_math(rgb: np.ndarray, params: dict) -> np.ndarray:
    x = np.clip(rgb, 0.0, 1.0).astype(np.float32)
    # 1) S-curve 胶片动态范围
    x = s_curve(x, contrast=params["contrast"], toe=params["toe"], shoulder=params["shoulder"])
    # 2) 三段式色轮（Lift 暗部 / Gamma 中间调 / Gain 高光）
    luma = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
    w_sh = np.clip(1.0 - luma * 1.85, 0.0, 1.0) ** 1.6
    w_hi = np.clip((luma - 0.35) * 1.54, 0.0, 1.0) ** 1.4
    w_mid = np.clip(1.0 - w_sh - w_hi, 0.0, 1.0)

    lift = np.array(params["lift"], dtype=np.float32)
    gamma = np.array(params["gamma"], dtype=np.float32)
    gain = np.array(params["gain"], dtype=np.float32)

    x = x + w_sh[..., None] * lift + w_mid[..., None] * gamma + w_hi[..., None] * gain
    # 3) Kodak 200T/2383 特征：保留靛蓝深邃、柔化高饱和霓虹红绿、肤色温润
    luma2 = (0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2])[..., None]
    sat = params["sat"]
    # 暗部与高光轻微退饱和（胶片 print 特性）
    local_sat = sat * (1.0 - 0.16 * w_sh[..., None] - 0.12 * w_hi[..., None])
    x = luma2 + (x - luma2) * local_sat
    # 保护布依靛蓝通道微沉稳
    b_dom = np.clip(x[..., 2] - np.maximum(x[..., 0], x[..., 1]), 0.0, 1.0)
    x[..., 1] += b_dom * params.get("indigo_teal", 0.04)
    x[..., 0] -= b_dom * 0.025
    return np.clip(x, 0.0, 1.0)


LUT_SPECS = {
    "Kodak_200T_2383_Guizhou_Master.cube": {
        "title": "Guizhou_of_Love_Kodak200T_Master",
        "contrast": 1.06, "toe": 0.018, "shoulder": 0.978,
        "lift": (-0.014, 0.002, 0.018),
        "gamma": (0.008, 0.004, -0.006),
        "gain": (0.024, 0.010, -0.020),
        "sat": 1.04, "indigo_teal": 0.045,
    },
    "01_Morning_Mist_WarmGold.cube": {
        "title": "S01_S07_S10_S11_MorningMist_WarmGold",
        "contrast": 1.02, "toe": 0.022, "shoulder": 0.982,
        "lift": (-0.012, 0.004, 0.022),
        "gamma": (0.012, 0.006, -0.008),
        "gain": (0.032, 0.016, -0.024),
        "sat": 1.05, "indigo_teal": 0.05,
    },
    "02_Dong_Firepit_LowKey.cube": {
        "title": "S02_Zhaoxing_Firepit_LowKey_WarmRed",
        "contrast": 1.12, "toe": 0.016, "shoulder": 0.968,
        "lift": (-0.008, -0.002, 0.012),
        "gamma": (0.024, 0.002, -0.018),
        "gain": (0.038, 0.008, -0.028),
        "sat": 1.02, "indigo_teal": 0.02,
    },
    "03_Miao_Night_TealGold.cube": {
        "title": "S03_Xijiang_Night_TealGold",
        "contrast": 1.10, "toe": 0.015, "shoulder": 0.975,
        "lift": (-0.024, 0.004, 0.030),
        "gamma": (0.006, 0.002, -0.006),
        "gain": (0.036, 0.014, -0.028),
        "sat": 1.08, "indigo_teal": 0.06,
    },
    "04_Prairie_Torch_Amber.cube": {
        "title": "S04_Axilixi_TorchFestival_Amber",
        "contrast": 1.11, "toe": 0.016, "shoulder": 0.972,
        "lift": (-0.016, -0.002, 0.020),
        "gamma": (0.020, 0.004, -0.016),
        "gain": (0.040, 0.012, -0.026),
        "sat": 1.06, "indigo_teal": 0.03,
    },
    "05_Fanjing_CloudSea_Gold.cube": {
        "title": "S05_S08_Fanjing_Xiaoqikong_Airy",
        "contrast": 1.04, "toe": 0.020, "shoulder": 0.985,
        "lift": (-0.014, 0.008, 0.018),
        "gamma": (0.006, 0.008, -0.004),
        "gain": (0.028, 0.014, -0.018),
        "sat": 1.06, "indigo_teal": 0.055,
    },
    "06_Chishui_Danxia_WarmRust.cube": {
        "title": "S06_S09_Chishui_Wanfenglin_WarmRust",
        "contrast": 1.09, "toe": 0.018, "shoulder": 0.972,
        "lift": (-0.010, -0.004, 0.010),
        "gamma": (0.022, 0.004, -0.016),
        "gain": (0.034, 0.010, -0.026),
        "sat": 1.05, "indigo_teal": 0.03,
    },
}


def write_cube(path: Path, params: dict, size: int = 33):
    grid = np.linspace(0.0, 1.0, size, dtype=np.float32)
    # Adobe .cube order: R fastest, then G, then B
    b, g, r = np.meshgrid(grid, grid, grid, indexing="ij")
    rgb = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    out = apply_grade_math(rgb, params)
    lines = [
        f"# Generated by Guizhou of Love 09_Color Grade_1_W",
        f'TITLE "{params["title"]}"',
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
        f"LUT_3D_SIZE {size}",
        "",
    ]
    lines.extend(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}" for row in out)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"LUT saved: {path.name} ({size}^3)")


SHOT_TO_LUT = {
    "SH_001": "01_Morning_Mist_WarmGold.cube",
    "SH_002": "01_Morning_Mist_WarmGold.cube",
    "SH_046": "02_Dong_Firepit_LowKey.cube",
    "SH_074": "03_Miao_Night_TealGold.cube",
    "SH_082": "04_Prairie_Torch_Amber.cube",
    "SH_094": "05_Fanjing_CloudSea_Gold.cube",
    "SH_100": "05_Fanjing_CloudSea_Gold.cube",
    "SH_116": "05_Fanjing_CloudSea_Gold.cube",
    "SH_129": "01_Morning_Mist_WarmGold.cube",
}


def fit_1080p(im: Image.Image) -> Image.Image:
    tw, th = 1920, 1080
    w, h = im.size
    sc = max(tw / w, th / h)
    nw, nh = int(round(w * sc)), int(round(h * sc))
    im2 = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    return im2.crop((x0, y0, x0 + tw, y0 + th))


def add_film_grain_and_vignette(arr: np.ndarray, seed: int = 42) -> np.ndarray:
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, 0.0085, (h, w, 1)).astype(np.float32)
    yy, xx = np.mgrid[-1:1:complex(h), -1:1:complex(w)]
    rad = np.sqrt(xx * xx + yy * yy)[..., None].astype(np.float32)
    vig = np.clip(1.0 - 0.14 * np.clip(rad - 0.55, 0.0, 1.0) ** 1.8, 0.84, 1.0)
    return np.clip(arr * vig + grain, 0.0, 1.0)


def main():
    for fname, params in LUT_SPECS.items():
        write_cube(LUT_DIR / fname, params, size=33)

    ref_dir = ROOT / "07_Video Reference_1_W" / "images"
    for p in sorted(ref_dir.glob("*.png")):
        key = next((k for k in SHOT_TO_LUT if k in p.name), None)
        lut_name = SHOT_TO_LUT.get(key, "Kodak_200T_2383_Guizhou_Master.cube")
        params = LUT_SPECS[lut_name]

        im = fit_1080p(Image.open(p).convert("RGB"))
        orig = np.asarray(im, dtype=np.float32) / 255.0
        graded = add_film_grain_and_vignette(apply_grade_math(orig, params), seed=abs(hash(p.name)) % 10000)

        im_g = Image.fromarray((graded * 255.0).round().astype(np.uint8))
        im_g.save(GRADED_DIR / f"graded_{p.name}", optimize=True)

        # 生成左右分屏对比图（1280x720）
        sm_o = im.resize((1280, 720), Image.Resampling.LANCZOS)
        sm_g = im_g.resize((1280, 720), Image.Resampling.LANCZOS)
        comp = sm_o.copy()
        comp.paste(sm_g.crop((640, 0, 1280, 720)), (640, 0))
        draw = ImageDraw.Draw(comp)
        draw.line([(640, 0), (640, 720)], fill=(245, 210, 120), width=3)
        draw.rectangle([(18, 18), (220, 56)], fill=(18, 22, 28))
        draw.rectangle([(660, 18), (1180, 56)], fill=(18, 22, 28))
        draw.text((32, 30), "BEFORE / ORIGINAL", fill=(235, 235, 235))
        draw.text((674, 30), f"AFTER / {lut_name.replace('.cube', '')}", fill=(248, 216, 138))
        comp.save(COMP_DIR / f"compare_{p.name}", optimize=True)
        print(f"Graded & Compared: {p.name} -> {lut_name}")


if __name__ == "__main__":
    main()
