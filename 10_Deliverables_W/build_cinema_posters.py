# -*- coding: utf-8 -*-
"""
10_Deliverables_W/build_cinema_posters.py
设计真正院线文艺剧情片级别的 16:9 电影封面海报（彻底告别黑底 PPT 与工程参数文字！）：
  1) Guizhou_of_Love_Poster_Dawn_16x9.png     — 开篇好花红晨雾丁达尔光（主封面，同步用于第一章 MP4 内嵌缩略图）
  2) Guizhou_of_Love_Poster_Wave_16x9.png     — 开场即浪 · 枫香染布与阿柚（东方非遗美学封面）
  3) Guizhou_of_Love_Poster_CloudSea_16x9.png — 梵净山云海十指相扣（全片情感高潮封面）
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "10_Deliverables_W" / "posters"
OUT.mkdir(parents=True, exist_ok=True)

FONT_SERIF = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
FONT_SONG = r"C:\Windows\Fonts\STSONG.TTF"
FONT_FANG = r"C:\Windows\Fonts\STFANGSO.TTF"


def load_serif(size: int, weight: int = 500):
    try:
        f = ImageFont.truetype(FONT_SERIF, size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        return f
    except Exception:
        return ImageFont.truetype(FONT_SONG, size)


def draw_spaced_text_centered(layer_draw, cx, y, text, font, fill, tracking=18):
    widths = [layer_draw.textbbox((0, 0), ch, font=font)[2] - layer_draw.textbbox((0, 0), ch, font=font)[0] for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x = cx - total_w / 2.0
    for ch, cw in zip(text, widths):
        layer_draw.text((x, y), ch, font=font, fill=fill)
        x += cw + tracking
    return total_w


def draw_vertical_spaced(layer_draw, x, top_y, text, font, fill, tracking=20):
    y = top_y
    for ch in text:
        bb = layer_draw.textbbox((0, 0), ch, font=font)
        cw = bb[2] - bb[0]
        ch_h = bb[3] - bb[1]
        layer_draw.text((x - cw / 2.0, y), ch, font=font, fill=fill)
        y += ch_h + tracking
    return y


def add_soft_gradient(im: Image.Image, top_alpha=0.28, bottom_alpha=0.40, side_alpha=0.0, side="left") -> Image.Image:
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    mask = np.ones((h, w), dtype=np.float32)
    if top_alpha > 0:
        t = np.clip(1.0 - yy / 0.42, 0.0, 1.0) ** 1.9
        mask *= (1.0 - top_alpha * t)
    if bottom_alpha > 0:
        b = np.clip((yy - 0.62) / 0.38, 0.0, 1.0) ** 1.9
        mask *= (1.0 - bottom_alpha * b)
    if side_alpha > 0:
        xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
        s = (np.clip(1.0 - xx / 0.45, 0.0, 1.0) if side == "left" else np.clip((xx - 0.55) / 0.45, 0.0, 1.0)) ** 1.8
        mask *= (1.0 - side_alpha * s)
    arr *= mask[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def composite_glow_text(base: Image.Image, draw_fn, blur_r=14, shadow_alpha=155, offset=(0, 3)):
    w, h = base.size
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_d = ImageDraw.Draw(sh)
    draw_fn(sh_d, (12, 16, 22, shadow_alpha), offset)
    sh = sh.filter(ImageFilter.GaussianBlur(blur_r))

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fg_d = ImageDraw.Draw(fg)
    draw_fn(fg_d, None, (0, 0))

    res = base.convert("RGBA")
    res = Image.alpha_composite(res, sh)
    res = Image.alpha_composite(res, fg)
    return res.convert("RGB")


def make_seal(base: Image.Image, x, y, char="黔", size=34):
    """极克制的传统朱砂小印记（非大红大紫，低饱和暗朱砂）"""
    res = base.convert("RGBA")
    ov = Image.new("RGBA", res.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    dr.rounded_rectangle([x, y, x + size, y + size], radius=4, fill=(148, 44, 34, 210), outline=(240, 218, 198, 120), width=1)
    f = load_serif(int(size * 0.58), 600)
    bb = dr.textbbox((0, 0), char, font=f)
    dr.text((x + (size - (bb[2] - bb[0])) / 2, y + (size - (bb[3] - bb[1])) / 2 - 2), char, font=f, fill=(248, 242, 232, 240))
    return Image.alpha_composite(res, ov).convert("RGB")


def build_dawn_poster():
    src = ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_001_haohuohong_dawn.png"
    im = Image.open(src).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    # 轻微压暗顶部雾天（保持空气通透感）与底部边缘，绝无生硬黑条
    im = add_soft_gradient(im, top_alpha=0.34, bottom_alpha=0.38)

    f_title = load_serif(112, 600)
    f_en = load_serif(18, 400)
    f_tag = load_serif(26, 400)
    f_ep = load_serif(20, 400)

    def painter(dr, override_col, off):
        ox, oy = off
        c_main = override_col or (253, 249, 241, 252)
        c_sub = override_col or (246, 238, 222, 238)
        c_dim = override_col or (244, 236, 220, 230)
        draw_spaced_text_centered(dr, 960 + ox, 86 + oy, "贵州之恋", f_title, c_main, tracking=48)
        draw_spaced_text_centered(dr, 960 + ox, 226 + oy, "A  LOVE  OF  GUIZHOU", f_en, c_dim, tracking=9)
        draw_spaced_text_centered(dr, 960 + ox, 952 + oy, "山水烟火 · 安放迷茫，也安放答案", f_tag, c_sub, tracking=10)
        draw_spaced_text_centered(dr, 960 + ox, 1002 + oy, "第一章  好花红初遇", f_ep, c_dim, tracking=8)

    im = composite_glow_text(im, painter, blur_r=14, shadow_alpha=200, offset=(0, 3))
    im = make_seal(im, 1304, 146, "黔", 36)
    out = OUT / "Guizhou_of_Love_Poster_Dawn_16x9.png"
    im.save(out, optimize=True)
    print("Saved:", out.name)


def build_wave_poster():
    src = ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_002_indigo_cloth_wave.png"
    im = Image.open(src).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    im = add_soft_gradient(im, top_alpha=0.22, bottom_alpha=0.45, side_alpha=0.42, side="left")

    f_title = load_serif(98, 600)
    f_sub = load_serif(24, 400)
    f_en = load_serif(16, 400)

    def painter(dr, override_col, off):
        ox, oy = off
        c_main = override_col or (252, 248, 240, 250)
        c_sub = override_col or (242, 234, 218, 234)
        draw_vertical_spaced(dr, 176 + ox, 152 + oy, "贵州之恋", f_title, c_main, tracking=28)
        draw_vertical_spaced(dr, 266 + ox, 178 + oy, "第一章·好花红", f_sub, c_sub, tracking=12)
        draw_spaced_text_centered(dr, 960 + ox, 990 + oy, "“它是要走出去的——线，拴在这儿。”", f_sub, c_sub, tracking=6)
        dr.text((116 + ox, 682 + oy), "OF GUIZHOU", font=f_en, fill=c_sub)

    im = composite_glow_text(im, painter, blur_r=14, shadow_alpha=205, offset=(0, 3))
    im = make_seal(im, 159, 622, "染", 34)
    out = OUT / "Guizhou_of_Love_Poster_Wave_16x9.png"
    im.save(out, optimize=True)
    print("Saved:", out.name)


def build_cloudsea_poster():
    src = ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_100_fanjing_hands_back.png"
    im = Image.open(src).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    im = add_soft_gradient(im, top_alpha=0.22, bottom_alpha=0.42, side_alpha=0.28, side="right")

    f_title = load_serif(86, 600)
    f_en = load_serif(15, 400)
    f_tag = load_serif(26, 400)

    def painter(dr, override_col, off):
        ox, oy = off
        c_main = override_col or (253, 249, 240, 250)
        c_sub = override_col or (246, 238, 222, 235)
        # 置于右侧云海天空留白区，完全避开沈东与阿柚头部
        draw_vertical_spaced(dr, 1715 + ox, 128 + oy, "贵州之恋", f_title, c_main, tracking=26)
        dr.text((1656 + ox, 608 + oy), "OF GUIZHOU", font=f_en, fill=c_sub)
        draw_spaced_text_centered(dr, 960 + ox, 988 + oy, "问题还在，只是答案——是过出来的", f_tag, c_sub, tracking=8)

    im = composite_glow_text(im, painter, blur_r=14, shadow_alpha=190, offset=(0, 3))
    im = make_seal(im, 1698, 554, "黔", 34)
    out = OUT / "Guizhou_of_Love_Poster_CloudSea_16x9.png"
    im.save(out, optimize=True)
    print("Saved:", out.name)


if __name__ == "__main__":
    build_dawn_poster()
    build_wave_poster()
    build_cloudsea_poster()
    print("ALL 3 CINEMA POSTERS READY!")
