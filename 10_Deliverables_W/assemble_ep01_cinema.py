# -*- coding: utf-8 -*-
"""
10_Deliverables_W/assemble_ep01_cinema.py
《贵州之恋》第一章：好花红初遇（EP01 电影级连贯成片精剪脚本）

设计原则（严格落实用户 4 项电影化要求）：
  1. 彻底告别黑底 PPT 封面与工程参数文字（零模型名、零费用、零 token 数）。
     - 开场 0.0s 直接由黑渐入好花红村晨雾航拍实景，天空留白处透明浮现《贵州之恋》片名与暗朱砂“黔”印。
     - MP4 内嵌主电影海报 `Guizhou_of_Love_Poster_Dawn_16x9.png` 作为封面缩略图（attached_pic）。
     - 尾声以最后一帧夜院碰杯暗化虚焦余韵自然淡出，呈现细腻章节落版与合规声明。
  2. 100% 纯净全屏 16:9（1920×1080）：
     - 顶部镜头信息条：0 px（彻底移除）。
     - 底部黑色字幕带：0 px（彻底移除）。
     - 字幕采用 NotoSerifSC 可变衬线体 + 双层柔光光学阴影透明 RGBA 叠加，零黑框、零重叠、高可读。
  3. 保留全部原生立体声环境音、鸟鸣、哼唱、原声吉他与同步对白（不叠多余合成垫乐），
     采用静态响度匹配 + 透明限幅器（alimiter）+ 帧精确 acrossfade / xfade 转场。
  4. 柔和 Kodak Vision3 200T 3D LUT（52% 混合度，保住肤色与夜院自然层次）。

输出文件（全部位于 10_Deliverables_W/）：
  - Guizhou_of_Love_EP01_Cinema_1080p.mp4      （正式放映版：开场天空片名 + 透明悬浮字幕 + 柔和落版 + 内嵌海报封面）
  - Guizhou_of_Love_EP01_CleanMaster_1080p.mp4 （纯净无字母版：100% 零文字零字幕 + 内嵌海报封面，方便二次剪辑）
  - subtitles/Guizhou_of_Love_EP01_Cinema.srt  （外挂 SRT 字幕，与放映版/母版时间轴完全对齐）
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CLIPS_DIR = ROOT / "06_Seedance Prompt_1_W" / "EP01_Clips"
LUT_SRC = ROOT / "09_Color Grade_1_W" / "luts" / "Kodak_200T_2383_Guizhou_Master.cube"
POSTER_SRC = ROOT / "10_Deliverables_W" / "posters" / "Guizhou_of_Love_Poster_Dawn_16x9.png"

OUT_DIR = ROOT / "10_Deliverables_W"
SUB_DIR = OUT_DIR / "subtitles"
WORK_DIR = OUT_DIR / "_tmp_build" / "ep01_cinema_work"

OUT_CLEAN = OUT_DIR / "Guizhou_of_Love_EP01_CleanMaster_1080p.mp4"
OUT_CINEMA = OUT_DIR / "Guizhou_of_Love_EP01_Cinema_1080p.mp4"
OUT_SRT = SUB_DIR / "Guizhou_of_Love_EP01_Cinema.srt"

FONT_SERIF = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
FONT_SONG = r"C:\Windows\Fonts\STSONG.TTF"

W, H = 1920, 1080
FPS = 24
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# 5 段素材（帧精确裁剪到 24fps 整数帧，末段保留完整尾音“成交。”）
# 静态增益基于实测 volumedetect 均值（P01:-31.8, P02:-22.6, ACT1:-22.3, ACT2:-17.4, ACT3:-18.4 dB）
CLIPS = [
    {"id": "P01", "file": "EP01_P01.mp4", "trim": 6.000, "gain_db": +7.2, "xfade_in": 0.000},
    {"id": "P02", "file": "EP01_P02.mp4", "trim": 4.000, "gain_db": +1.5, "xfade_in": 0.500},
    {"id": "ACT_1", "file": "EP01_ACT_1.mp4", "trim": 20.000, "gain_db": +2.6, "xfade_in": 0.500},
    {"id": "ACT_2", "file": "EP01_ACT_2.mp4", "trim": 20.000, "gain_db": -1.2, "xfade_in": 0.375},
    {"id": "ACT_3", "file": "EP01_ACT_3.mp4", "trim": 20.042, "gain_db": -0.2, "xfade_in": 0.375},
]

LUT_OPACITY = 0.52  # 52% Kodak 200T 3D LUT，兼具胶片暖润感与夜戏/肤色自然度
END_TAIL_DUR = 3.600  # 正式版尾声余韵时长（从碰杯末帧柔焦暗化淡入）
END_TAIL_XFADE = 0.750  # 碰杯末帧进入暗化落版的柔和叠化（在“成交。”收声后平滑展开）


def run_cmd(cmd: list[str], cwd: Path | None = None, desc: str = "") -> None:
    print(f"\n>>> {desc or 'Running command'}")
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        print("STDERR TAIL:\n", proc.stderr[-3000:])
        raise RuntimeError(f"Command failed ({proc.returncode}): {desc}")


def load_serif(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    try:
        f = ImageFont.truetype(FONT_SERIF, size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        return f
    except Exception:
        return ImageFont.truetype(FONT_SONG, size)


def draw_spaced_centered(
    dr: ImageDraw.ImageDraw, cx: float, y: float, text: str, font: ImageFont.FreeTypeFont, fill, tracking: float = 0
) -> float:
    widths = []
    for ch in text:
        bb = dr.textbbox((0, 0), ch, font=font)
        widths.append(bb[2] - bb[0])
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x = cx - total_w / 2.0
    for ch, cw in zip(text, widths):
        bb = dr.textbbox((0, 0), ch, font=font)
        dr.text((x - bb[0], y), ch, font=font, fill=fill)
        x += cw + tracking
    return total_w


def build_opening_title_png(out_path: Path) -> None:
    """透明 1920x360 天空片名浮层（与主海报 Dawn 保持完全一致的院线字体与暗朱砂“黔”印）"""
    h = 360
    sh_wide = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    sh_tight = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    fg = Image.new("RGBA", (W, h), (0, 0, 0, 0))

    f_title = load_serif(106, 600)
    f_en = load_serif(17, 400)

    def paint(dr: ImageDraw.ImageDraw, col_main, col_en, ox=0, oy=0):
        tw = draw_spaced_centered(dr, W / 2 + ox, 78 + oy, "贵州之恋", f_title, col_main, tracking=46)
        draw_spaced_centered(dr, W / 2 + ox, 212 + oy, "A  LOVE  OF  GUIZHOU", f_en, col_en, tracking=9)
        return tw

    paint(ImageDraw.Draw(sh_wide), (10, 15, 22, 185), (8, 12, 18, 220), 0, 4)
    sh_wide = sh_wide.filter(ImageFilter.GaussianBlur(14))

    paint(ImageDraw.Draw(sh_tight), (10, 14, 20, 170), (6, 10, 16, 235), 0, 1)
    sh_tight = sh_tight.filter(ImageFilter.GaussianBlur(2.8))

    title_w = paint(ImageDraw.Draw(fg), (253, 249, 241, 250), (250, 244, 232, 248), 0, 0)

    # 低饱和传统暗朱砂“黔”小印（依据片名实际宽度动态对齐右侧）
    seal_s = 34
    seal_x = int(round(W / 2 + title_w / 2 + 24))
    seal_y = 140
    seal_layer = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(seal_layer)
    sd.rounded_rectangle(
        [seal_x, seal_y, seal_x + seal_s, seal_y + seal_s],
        radius=4,
        fill=(148, 44, 34, 212),
        outline=(244, 224, 204, 130),
        width=1,
    )
    f_seal = load_serif(int(seal_s * 0.58), 600)
    bb = sd.textbbox((0, 0), "黔", font=f_seal)
    sw, sh_ch = bb[2] - bb[0], bb[3] - bb[1]
    sd.text(
        (seal_x + (seal_s - sw) / 2 - bb[0], seal_y + (seal_s - sh_ch) / 2 - bb[1] - 1),
        "黔",
        font=f_seal,
        fill=(250, 244, 234, 244),
    )

    comp = Image.alpha_composite(sh_wide, sh_tight)
    comp = Image.alpha_composite(comp, fg)
    comp = Image.alpha_composite(comp, seal_layer)
    comp.save(out_path)


def build_subtitle_png(
    out_path: Path,
    text: str,
    style: str = "dialogue",
    top_label: str | None = None,
) -> None:
    """
    生成 1920x220 透明悬浮字幕 PNG（严格零黑带、零矩形底框！）。
    使用双层柔光光学阴影（紧贴描边软影 + 宽幅环境光晕），保证任何明暗画面都清晰通透。
    """
    sh_h = 220
    sh_wide = Image.new("RGBA", (W, sh_h), (0, 0, 0, 0))
    sh_tight = Image.new("RGBA", (W, sh_h), (0, 0, 0, 0))
    fg = Image.new("RGBA", (W, sh_h), (0, 0, 0, 0))

    if style == "poem":
        f_main = load_serif(34, 400)
        tracking = 8
        fg_col = (246, 239, 224, 238)
        base_y = 112 if top_label else 120
    elif style == "chapter_verse":
        f_main = load_serif(36, 400)
        tracking = 10
        fg_col = (250, 245, 235, 244)
        base_y = 114
    else:
        f_main = load_serif(40, 500)
        tracking = 2.5
        fg_col = (252, 248, 240, 248)
        base_y = 116

    f_top = load_serif(22, 400)

    def paint(dr: ImageDraw.ImageDraw, col_main, col_top, ox=0, oy=0):
        if top_label:
            draw_spaced_centered(dr, W / 2 + ox, 74 + oy, top_label, f_top, col_top, tracking=7)
        draw_spaced_centered(dr, W / 2 + ox, base_y + oy, text, f_main, col_main, tracking=tracking)

    # 宽幅柔和阴影（只跟随字形，绝非矩形黑带）
    paint(ImageDraw.Draw(sh_wide), (6, 9, 14, 190), (6, 9, 14, 175), 0, 3)
    sh_wide = sh_wide.filter(ImageFilter.GaussianBlur(10.5))

    # 紧贴字形边缘的细腻抗反光影
    paint(ImageDraw.Draw(sh_tight), (5, 7, 12, 225), (5, 7, 12, 210), 0, 1)
    sh_tight = sh_tight.filter(ImageFilter.GaussianBlur(2.4))

    # 主体文字
    paint(ImageDraw.Draw(fg), fg_col, (238, 230, 214, 222), 0, 0)

    comp = Image.alpha_composite(sh_wide, sh_tight)
    comp = Image.alpha_composite(comp, fg)
    comp.save(out_path)


def build_end_tail_card(last_frame_path: Path, out_path: Path) -> None:
    """
    电影感暗化虚焦余韵落版（绝非 PPT 黑底金线框！）：
    基于 ACT_3 末帧夜院暖灯碰杯画面做大半径柔焦 + 深靛炭暗角，留存一抹余温。
    """
    # 降采样后大半径柔焦，彻底化去双杯暗斑轮廓，仅留夜院暖木灯火的均匀胶片余温
    im = Image.open(last_frame_path).convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(64)).resize((W, H), Image.Resampling.BICUBIC)
    arr = np.asarray(im, dtype=np.float32)

    # 柔和暗化并叠入极克制的深靛炭电影氛围（中心保留微弱暖灯径向余韵）
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.52)
    ny = (yy - H * 0.49) / (H * 0.54)
    rad = np.sqrt(nx * nx + ny * ny)
    vignette = np.clip(1.0 - 0.68 * (rad ** 1.45), 0.14, 1.0)

    dark_indigo = np.array([10.0, 11.5, 14.5], dtype=np.float32)
    blended = dark_indigo * 0.84 + (arr * 0.22) * vignette[..., None]
    base = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    f_chap = load_serif(46, 500)
    f_next = load_serif(22, 400)
    f_note = load_serif(15, 400)

    def paint(dr: ImageDraw.ImageDraw, c1, c2, c3, ox=0, oy=0):
        cw = draw_spaced_centered(dr, W / 2 + ox, 468 + oy, "第一章  好花红初遇", f_chap, c1, tracking=18)
        draw_spaced_centered(dr, W / 2 + ox, 548 + oy, "未完待续 · 下一站  肇兴侗寨", f_next, c2, tracking=9)
        draw_spaced_centered(
            dr,
            W / 2 + ox,
            1002 + oy,
            "剧中人物与家族情节为艺术创作，历史与非遗背景真实",
            f_note,
            c3,
            tracking=3,
        )
        return cw

    paint(ImageDraw.Draw(sh), (4, 6, 10, 180), (4, 6, 10, 160), (4, 6, 10, 130), 0, 3)
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    chap_w = paint(
        ImageDraw.Draw(fg),
        (248, 242, 231, 240),
        (220, 210, 192, 205),
        (196, 188, 174, 138),
        0,
        0,
    )

    # 右侧极小暗朱砂“黔”印（动态贴合章节名右侧，克制收束）
    seal_s = 28
    seal_x = int(round(W / 2 + chap_w / 2 + 20))
    seal_y = 486
    sd = ImageDraw.Draw(fg)
    sd.rounded_rectangle(
        [seal_x, seal_y, seal_x + seal_s, seal_y + seal_s],
        radius=3,
        fill=(142, 44, 34, 178),
        outline=(236, 218, 198, 95),
        width=1,
    )
    f_seal = load_serif(16, 600)
    bb = sd.textbbox((0, 0), "黔", font=f_seal)
    sw, sh_ch = bb[2] - bb[0], bb[3] - bb[1]
    sd.text(
        (seal_x + (seal_s - sw) / 2 - bb[0], seal_y + (seal_s - sh_ch) / 2 - bb[1] - 1),
        "黔",
        font=f_seal,
        fill=(248, 242, 232, 228),
    )

    out = Image.alpha_composite(base, sh)
    out = Image.alpha_composite(out, fg).convert("RGB")
    out.save(out_path)


def format_srt_ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hh = ms // 3600000
    ms %= 3600000
    mm = ms // 60000
    ms %= 60000
    ss = ms // 1000
    ms %= 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def embed_cover_poster(src_mp4: Path, poster_jpg: Path, dst_mp4: Path, desc: str) -> None:
    """零重编码封装主海报为 MP4 内嵌封面缩略图（attached_pic）"""
    tmp_out = dst_mp4.with_suffix(".mux_tmp.mp4")
    cmd = [
        FFMPEG,
        "-y",
        "-i",
        str(src_mp4),
        "-i",
        str(poster_jpg),
        "-map",
        "0:v:0",
        "-map",
        "0:a:0",
        "-map",
        "1:v:0",
        "-c:v:0",
        "copy",
        "-c:a:0",
        "copy",
        "-c:v:1",
        "copy",
        "-disposition:v:0",
        "default",
        "-disposition:v:1",
        "attached_pic",
        "-metadata",
        "title=贵州之恋 · 第一章 好花红初遇",
        "-metadata",
        "comment=山水烟火 · 安放迷茫，也安放答案",
        "-movflags",
        "+faststart",
        str(tmp_out),
    ]
    run_cmd(cmd, desc=desc)
    shutil.move(str(tmp_out), str(dst_mp4))


def probe_summary(mp4: Path) -> str:
    r = subprocess.run(
        [FFMPEG, "-i", str(mp4)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    dur = re.search(r"Duration:\s*(\d+:\d+:\d+\.\d+)", r.stderr)
    streams = [ln.strip() for ln in r.stderr.splitlines() if "Stream #" in ln]
    sz = mp4.stat().st_size / (1024 * 1024)
    lines = [f"{mp4.name}: {sz:.2f} MB | Duration {dur.group(1) if dur else '?'}"]
    for s in streams:
        lines.append(f"  {s}")
    return "\n".join(lines)


def main() -> int:
    cinema_only = "--cinema-only" in sys.argv
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    if not cinema_only and WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    # 1. 校验输入素材
    for c in CLIPS:
        p = CLIPS_DIR / c["file"]
        if not p.exists():
            raise FileNotFoundError(f"Missing clip: {p}")
    if not LUT_SRC.exists():
        raise FileNotFoundError(f"Missing LUT: {LUT_SRC}")
    if not POSTER_SRC.exists():
        raise FileNotFoundError(f"Missing Poster: {POSTER_SRC}")

    # 拷贝 LUT 到无空格/无盘符冒号的局部目录，彻底规避 Windows FFmpeg lut3d 路径转义问题
    local_lut = WORK_DIR / "kodak200t.cube"
    shutil.copy2(LUT_SRC, local_lut)

    # 准备高质量 JPEG 内嵌封面缩略图（Windows 资源管理器/主流播放器兼容性最佳）
    poster_jpg = WORK_DIR / "cover_dawn.jpg"
    Image.open(POSTER_SRC).convert("RGB").resize((W, H), Image.Resampling.LANCZOS).save(
        poster_jpg, format="JPEG", quality=94, subsampling=0
    )

    # 2. 计算精确时间轴偏移（与 xfade / acrossfade 完全一致）
    starts: dict[str, float] = {}
    cursor = 0.0
    for i, c in enumerate(CLIPS):
        if i == 0:
            starts[c["id"]] = 0.0
            cursor = c["trim"]
        else:
            t0 = cursor - c["xfade_in"]
            starts[c["id"]] = t0
            cursor = t0 + c["trim"]
    story_end = cursor
    print("Timeline starts:", {k: round(v, 3) for k, v in starts.items()}, "| story_end =", round(story_end, 3))

    story_mkv = WORK_DIR / "story_master.mkv"
    if cinema_only and story_mkv.exists() and OUT_CLEAN.exists():
        print(">>> [--cinema-only] 复用已完成的 story_master.mkv 与 CleanMaster")
    else:
        # 3. 逐段预处理（全屏 1920x1080 24fps + 52% Kodak 200T 调色 + 轻微锐化 + 响度匹配 & 限幅）
        #    使用分段高质量中间文件（crf 14），保证后续拼接与字幕叠加极速且零内存溢出
        norm_files: list[Path] = []
        for c in CLIPS:
            src = CLIPS_DIR / c["file"]
            out_seg = WORK_DIR / f"norm_{c['id']}.mp4"
            vf = (
                f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={W}:{H},fps={FPS},setsar=1,format=rgb24,split=2[orig][forlut];"
                f"[forlut]lut3d=kodak200t.cube[graded];"
                f"[graded][orig]blend=all_mode=normal:all_opacity={LUT_OPACITY},"
                f"unsharp=3:3:0.22:3:3:0.0,format=yuv420p"
            )
            af = (
                f"aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"volume={c['gain_db']:+.2f}dB,"
                f"alimiter=limit=0.89:attack=5:release=60:level=disabled"
            )
            cmd = [
                FFMPEG,
                "-y",
                "-i",
                str(src),
                "-t",
                f"{c['trim']:.3f}",
                "-vf",
                vf,
                "-af",
                af,
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "14",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "pcm_s16le",
                "-f",
                "matroska",
                str(out_seg.with_suffix(".mkv")),
            ]
            run_cmd(cmd, cwd=WORK_DIR, desc=f"预处理与 Kodak 200T 调色：{c['id']} ({c['trim']:.3f}s)")
            norm_files.append(out_seg.with_suffix(".mkv"))

        # 4. 拼接 5 段为无字主干母版（xfade + acrossfade，开头 0.45s 渐入）
        fc_parts: list[str] = []
        prev_v = "0:v"
        for i in range(1, len(CLIPS)):
            c = CLIPS[i]
            off = starts[c["id"]]
            d = c["xfade_in"]
            nxt = f"v{i}"
            fc_parts.append(f"[{prev_v}][{i}:v]xfade=transition=fade:duration={d:.3f}:offset={off:.3f}[{nxt}]")
            prev_v = nxt
        fc_parts.append(f"[{prev_v}]fade=t=in:st=0:d=0.45[vout]")

        prev_a = "0:a"
        for i in range(1, len(CLIPS)):
            c = CLIPS[i]
            d = c["xfade_in"]
            nxt = f"a{i}"
            fc_parts.append(f"[{prev_a}][{i}:a]acrossfade=d={d:.3f}:c1=tri:c2=tri[{nxt}]")
            prev_a = nxt
        fc_parts.append(f"[{prev_a}]afade=t=in:st=0:d=0.45[aout]")

        cmd_concat = [FFMPEG, "-y"]
        for nf in norm_files:
            cmd_concat += ["-i", str(nf)]
        cmd_concat += [
            "-filter_complex",
            ";".join(fc_parts),
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "14",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "pcm_s16le",
            str(story_mkv),
        ]
        run_cmd(cmd_concat, desc="无缝叠化拼接五段连贯剧情主干")

        # 5. 输出【纯净无字母版 CleanMaster】（末帧延长 0.75s 并柔和淡黑，零文字零字幕）
        clean_raw = WORK_DIR / "clean_raw.mp4"
        clean_pad = 0.750
        clean_total = story_end + clean_pad
        run_cmd(
            [
                FFMPEG,
                "-y",
                "-i",
                str(story_mkv),
                "-vf",
                f"tpad=stop_mode=clone:stop_duration={clean_pad:.3f},fade=t=out:st={story_end - 0.15:.3f}:d=0.85,format=yuv420p",
                "-af",
                f"apad=pad_dur={clean_pad:.3f},afade=t=out:st={story_end - 0.12:.3f}:d=0.55",
                "-t",
                f"{clean_total:.3f}",
                "-c:v",
                "libx264",
                "-profile:v",
                "high",
                "-level:v",
                "4.1",
                "-preset",
                "slow",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "44100",
                str(clean_raw),
            ],
            desc="编码纯净无字母版（1080p High / CRF 17）",
        )
        embed_cover_poster(clean_raw, poster_jpg, OUT_CLEAN, "内嵌主海报封面至纯净无字母版")

    # 6. 提取 ACT_3 调色后末帧，生成柔焦余韵尾声落版 PNG + 渲染透明片名 & 悬浮字幕 PNG
    last_frame_png = WORK_DIR / "act3_last_frame.png"
    run_cmd(
        [
            FFMPEG,
            "-y",
            "-ss",
            f"{story_end - 0.12:.3f}",
            "-i",
            str(story_mkv),
            "-vframes",
            "1",
            str(last_frame_png),
        ],
        desc="提取夜院碰杯末帧用于尾声余韵落版",
    )
    end_card_png = WORK_DIR / "end_tail_card.png"
    build_end_tail_card(last_frame_png, end_card_png)

    title_png = WORK_DIR / "opening_sky_title.png"
    build_opening_title_png(title_png)

    # 精确字幕时间表（基于此前实听 3 段原声音轨核验，零重叠断言校验）
    # (clip_id, rel_start, rel_end, text, style, optional_top_label)
    raw_cues = [
        ("P01", 4.05, 5.45, "暧暧远人村，依依墟里烟", "chapter_verse", "七月上旬 · 黔南惠水"),
        # P02 染布迎面掀浪：纯视觉呼吸，零字幕
        ("ACT_1", 11.75, 13.20, "全是问题呀？", "dialogue", None),
        ("ACT_1", 13.75, 16.65, "职业病，我是出版社编辑。", "dialogue", None),
        ("ACT_1", 17.75, 19.60, "活的文化嘛——跟我来！", "dialogue", None),
        ("ACT_2", 5.90, 7.08, "风筝掉进染缸啦？", "dialogue", None),
        ("ACT_2", 7.28, 8.95, "断线的，飞远没回来。", "dialogue", None),
        ("ACT_2", 11.70, 13.05, "手要稳。", "dialogue", None),
        ("ACT_2", 14.25, 16.12, "客人进寨就是客——吃！", "dialogue", None),
        ("ACT_2", 16.35, 17.68, "嘿哟——起！", "dialogue", None),
        ("ACT_2", 17.92, 19.58, "一家有事，全寨来帮。", "dialogue", None),
        ("ACT_3", 3.85, 5.85, "我这次来，带了一本子问题。", "dialogue", None),
        ("ACT_3", 7.25, 9.80, "巧了，我想让枫香染走出大山。", "dialogue", None),
        ("ACT_3", 10.18, 11.88, "稻花香里说丰年", "poem", None),
        ("ACT_3", 14.20, 15.98, "明天，我送布去黎平。", "dialogue", None),
        ("ACT_3", 16.20, 18.28, "捎上我呗——工钱，我帮你搬布。", "dialogue", None),
        ("ACT_3", 18.98, 20.00, "成交。", "dialogue", None),
    ]

    cues: list[dict] = []
    for idx, (cid, rs, re_s, txt, style, top_lbl) in enumerate(raw_cues, start=1):
        abs_s = starts[cid] + rs
        abs_e = starts[cid] + re_s
        if cues:
            gap = abs_s - cues[-1]["end"]
            assert gap >= 0.15, f"Subtitle overlap/too close at cue {idx}: gap={gap:.3f}s ({cues[-1]['text']} -> {txt})"
        png_p = WORK_DIR / f"cue_{idx:02d}.png"
        build_subtitle_png(png_p, txt, style=style, top_label=top_lbl)
        cues.append(
            {
                "idx": idx,
                "start": abs_s,
                "end": abs_e,
                "dur": abs_e - abs_s,
                "text": txt,
                "top_label": top_lbl,
                "png": png_p,
            }
        )

    # 7. 写出外挂 SRT（与正式版和纯净无字母版时间轴完全同步）
    srt_lines: list[str] = []
    for q in cues:
        srt_lines.append(str(q["idx"]))
        srt_lines.append(f"{format_srt_ts(q['start'])} --> {format_srt_ts(q['end'])}")
        if q["top_label"]:
            srt_lines.append(q["top_label"])
        srt_lines.append(q["text"])
        srt_lines.append("")
    OUT_SRT.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"Saved external SRT: {OUT_SRT} ({len(cues)} cues, 0 overlaps verified)")

    # 8. 为正式版接上柔焦暗化余韵落版
    # story_end=68.292，“成交。”在 68.250 收完；先 tpad 0.65s 保留暖灯碰杯余韵，
    # 再从 68.192s 开始柔和叠化 0.75s 进暗化落版，说话时画面仍清晰温暖，随后自然沉入深靛暗角余韵。
    hold_pad = 0.650
    tail_xfade_offset = story_end + hold_pad - END_TAIL_XFADE  # 68.192s
    cinema_total = tail_xfade_offset + END_TAIL_DUR  # ~71.792s

    # 构造 filter_complex：先接尾声落版，再叠加开场天空片名与 16 条透明悬浮字幕 PNG
    cmd_cin = [
        FFMPEG,
        "-y",
        "-i",
        str(story_mkv),  # input 0: 主干视频+音频
        "-loop",
        "1",
        "-framerate",
        str(FPS),
        "-t",
        f"{END_TAIL_DUR:.3f}",
        "-i",
        str(end_card_png),  # input 1: 尾声落版
        "-loop",
        "1",
        "-framerate",
        str(FPS),
        "-t",
        "3.350",
        "-i",
        str(title_png),  # input 2: 开场天空片名（0.60s ~ 3.95s）
    ]
    for q in cues:
        cmd_cin += [
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{q['dur']:.3f}",
            "-i",
            str(q["png"]),
        ]

    fc: list[str] = []
    # 主干末尾略作停留 + 统一 timebase(1/24) 后叠化进尾声余韵落版 + 结尾 0.90s 柔和淡黑
    fc.append(
        f"[0:v]fps={FPS},tpad=stop_mode=clone:stop_duration={hold_pad:.3f},"
        f"format=yuv420p,settb=1/{FPS},setpts=N/{FPS}/TB[vbase]"
    )
    fc.append(
        f"[1:v]fps={FPS},format=yuv420p,fade=t=out:st={END_TAIL_DUR - 0.90:.3f}:d=0.90,"
        f"settb=1/{FPS},setpts=N/{FPS}/TB[vtail]"
    )
    fc.append(
        f"[vbase][vtail]xfade=transition=fade:duration={END_TAIL_XFADE:.3f}:offset={tail_xfade_offset:.3f}[vfull]"
    )

    # 开场天空片名（0.60s 淡入 0.55s -> 停留 -> 3.95s 前淡出 0.60s）
    title_start = 0.600
    title_dur = 3.350
    fc.append(
        f"[2:v]format=rgba,"
        f"fade=t=in:st=0:d=0.55:alpha=1,"
        f"fade=t=out:st={title_dur - 0.60:.3f}:d=0.60:alpha=1,"
        f"setpts=PTS-STARTPTS+{title_start:.3f}/TB[ov_title]"
    )
    fc.append(
        f"[vfull][ov_title]overlay=0:0:eof_action=pass:enable='between(t,{title_start:.3f},{title_start + title_dur:.3f})'[vt0]"
    )

    # 逐条叠加透明悬浮字幕（y=860, 1920x220 透明层，绝无黑带）
    cur_v = "vt0"
    for k, q in enumerate(cues):
        inp_idx = 3 + k
        d = q["dur"]
        fd = min(0.14, d * 0.22)
        s = q["start"]
        e = q["end"]
        fc.append(
            f"[{inp_idx}:v]format=rgba,"
            f"fade=t=in:st=0:d={fd:.3f}:alpha=1,"
            f"fade=t=out:st={d - fd:.3f}:d={fd:.3f}:alpha=1,"
            f"setpts=PTS-STARTPTS+{s:.3f}/TB[ovc{k}]"
        )
        nxt_v = f"vc{k}"
        fc.append(
            f"[{cur_v}][ovc{k}]overlay=0:{H - 220}:eof_action=pass:enable='between(t,{s:.3f},{e:.3f})'[{nxt_v}]"
        )
        cur_v = nxt_v

    fc.append(f"[{cur_v}]format=yuv420p[v_final]")

    # 音频延展静音垫齐至 cinema_total，在“成交。”收声（68.25s）后柔和淡出 0.30s
    pad_audio = cinema_total - story_end + 0.2
    fc.append(
        f"[0:a]afade=t=out:st={story_end - 0.12:.3f}:d=0.12,apad=pad_dur={pad_audio:.3f},atrim=0:{cinema_total:.3f}[a_final]"
    )

    fc_str = ";".join(fc)
    fc_script = WORK_DIR / "cinema_filter.txt"
    fc_script.write_text(";\n".join(fc), encoding="utf-8")

    cinema_raw = WORK_DIR / "cinema_raw.mp4"
    cmd_cin += [
        "-filter_complex",
        fc_str,
        "-map",
        "[v_final]",
        "-map",
        "[a_final]",
        "-t",
        f"{cinema_total:.3f}",
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-preset",
        "slow",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "44100",
        str(cinema_raw),
    ]
    run_cmd(cmd_cin, desc="合成正式放映版（透明天空片名 + 无黑带悬浮字幕 + 柔焦落版）")
    embed_cover_poster(cinema_raw, poster_jpg, OUT_CINEMA, "内嵌主海报封面至正式放映版")

    print("\n================ FINAL DELIVERABLES ================")
    print(probe_summary(OUT_CINEMA))
    print(probe_summary(OUT_CLEAN))
    print(f"{OUT_SRT.name}: {OUT_SRT.stat().st_size} bytes | {len(cues)} cues")
    print("====================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
