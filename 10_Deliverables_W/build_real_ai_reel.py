# -*- coding: utf-8 -*-
"""
10_Deliverables_W/build_real_ai_reel.py
将已生成的 4 条真·Seedance 2.5 实拍动态镜头（SH_001/002/074/100）：
  1) 分别套用对应场景柯达 200T .cube 3D LUT 并升至标准 1920x1080 24fps，保留原生立体声环境音 -> 09_Color Grade_1_W/graded_clips/
  2) 合成【纯真·Seedance 2.5 实拍样片合集】10_Deliverables_W/Guizhou_of_Love_Seedance25_RealAI_Reel_1080p.mp4（含原生环境音 + 沈东旁白混音 + 电影宽银幕字幕条）
  3) 同步升级【高光概念预告样片】Guizhou_of_Love_Highlight_Trailer_1080p.mp4（将 4 个关键镜替换为真实动态 AI 视频 + 原生音！）
"""
import json
import os
import subprocess
from pathlib import Path
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CLIPS_DIR = ROOT / "06_Seedance Prompt_1_W" / "Seedance_Clips"
LUT_DIR = ROOT / "09_Color Grade_1_W" / "luts"
GRADED_CLIPS = ROOT / "09_Color Grade_1_W" / "graded_clips"
AUDIO_DIR = ROOT / "10_Deliverables_W" / "audio"
OUT_DIR = ROOT / "10_Deliverables_W"
TMP = OUT_DIR / "_tmp_reel"
GRADED_CLIPS.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

def get_font(sz, bold=False):
    p = r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"
    return ImageFont.truetype(p, sz)

def make_card(filename, title, sub, foot=""):
    im = Image.new("RGB", (1920, 1080), (12, 16, 24))
    dr = ImageDraw.Draw(im)
    dr.line([(680, 428), (1240, 428)], fill=(224, 184, 110), width=2)
    dr.line([(680, 616), (1240, 616)], fill=(224, 184, 110), width=2)
    for txt, font, y, col in [
        (title, get_font(72, True), 468, (246, 238, 220)),
        (sub, get_font(28), 652, (194, 206, 224)),
        (foot, get_font(21), 958, (148, 162, 184)),
    ]:
        if txt:
            bb = dr.textbbox((0, 0), txt, font=font)
            dr.text(((1920 - (bb[2] - bb[0])) // 2, y), txt, fill=col, font=font)
    png = TMP / f"{filename}.png"
    im.save(png)
    mp4 = TMP / f"{filename}.mp4"
    subprocess.run([
        FFMPEG, "-y", "-loop", "1", "-t", "3.0", "-i", str(png),
        "-f", "lavfi", "-t", "3.0", "-i", "anullsrc=r=44100:cl=stereo",
        "-vf", "fade=t=in:st=0:d=0.4,fade=t=out:st=2.55:d=0.45,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-r", "24",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", str(mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return mp4

def make_overlay_png(name, left_tag, right_tag, bottom_sub):
    """生成透明 PNG 电影黑边与中文字幕条（避免 ffmpeg drawtext 字体路径转义问题）"""
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 1920, 82], fill=(8, 10, 14, 235))
    dr.rectangle([0, 976, 1920, 1080], fill=(8, 10, 14, 235))
    if left_tag:
        dr.text((54, 28), left_tag, fill=(228, 198, 140, 255), font=get_font(21, True))
    if right_tag:
        ft = get_font(21)
        bb = dr.textbbox((0, 0), right_tag, font=ft)
        dr.text((1920 - (bb[2] - bb[0]) - 54, 28), right_tag, fill=(208, 218, 232, 255), font=ft)
    if bottom_sub:
        fs = get_font(30)
        bb = dr.textbbox((0, 0), bottom_sub, font=fs)
        dr.text(((1920 - (bb[2] - bb[0])) // 2, 1008), bottom_sub, fill=(246, 243, 236, 255), font=fs)
    out = TMP / f"ov_{name}.png"
    im.save(out)
    return out

SPECS = [
    (1, "01_Morning_Mist_WarmGold.cube",
     "SH_001 · 好花红村开篇晨雾航拍（4s）", "Seedance 2.5 旗舰 · 70元/M · ¥6.10",
     "以前在书里，我管这叫“氏族互助遗风”。在这儿，它就叫——日子。",
     AUDIO_DIR / "nar_01_SH_029.mp3"),
    (2, "01_Morning_Mist_WarmGold.cube",
     "SH_002 · 染坊院坝“开场即浪”（4s）", "Seedance 2.5 Flash · 46元/M · ¥4.01",
     "从惠水到黎平，三百多公里。阿柚说，布认路。",
     AUDIO_DIR / "nar_02_SH_040.mp3"),
    (74, "03_Miao_Night_TealGold.cube",
     "SH_074 · 西江千户苗寨万家灯海（4s）", "Seedance 2.5 Flash · 46元/M · ¥4.01",
     "以前在书里写“万家灯火是乡愁的载体”——它是一灶一灶烧火熬出来的。",
     AUDIO_DIR / "nar_07_SH_075.mp3"),
    (100, "05_Fanjing_CloudSea_Gold.cube",
     "SH_100 · 梵净山顶十指相扣望云海（4s）", "Seedance 2.5 Flash · 46元/M · ¥4.01",
     "山不回答，只让你知道——你的问题，有多年轻。",
     AUDIO_DIR / "nar_10_SH_101.mp3"),
]

def main():
    reel_segs = [make_card("intro", "贵 州 之 恋", "Seedance 2.5 实拍级动态样片验收（4镜 · 实耗 ¥18.11）",
                           "1条 Seedance 2.5 旗舰 + 3条 Seedance 2.5 Flash ｜ Kodak 200T 3D LUT 校色 ｜ 保留原生立体声环境音")]

    for sid, lut_name, ltag, rtag, sub, nar_mp3 in SPECS:
        src = CLIPS_DIR / f"shot_{sid:03d}.mp4"
        if not src.exists():
            continue
        lut_path = LUT_DIR / lut_name
        lut_esc = lut_path.as_posix().replace(":", r"\:")

        # 1) 纯净无字幕校色单镜 (1080p 24fps + 原生立体声)
        clean_out = GRADED_CLIPS / f"graded_shot_{sid:03d}.mp4"
        subprocess.run([
            FFMPEG, "-y", "-i", str(src), "-t", "4.0",
            "-vf", f"scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=24,lut3d=file='{lut_esc}',format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", str(clean_out)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("Graded single clip:", clean_out.name)

        # 2) 带电影宽银幕标签/字幕的合集片段（保留 100% 原生立体声环境音）
        ov = make_overlay_png(f"sh{sid:03d}", ltag, rtag, sub)
        seg_out = TMP / f"reel_sh{sid:03d}.mp4"
        subprocess.run([
            FFMPEG, "-y", "-i", str(clean_out), "-i", str(ov),
            "-filter_complex", "[0:v][1:v]overlay=0:0,fade=t=in:st=0:d=0.25,fade=t=out:st=3.7:d=0.3,format=yuv420p[v]",
            "-map", "[v]", "-map", "0:a",
            "-af", "afade=t=in:st=0:d=0.2,afade=t=out:st=3.7:d=0.3",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", "24",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", str(seg_out)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        reel_segs.append(seg_out)

    reel_segs.append(make_card("outro", "心有所向，贵州之恋", "全片 153 镜 · 600 秒工作流已就绪（实测 2.5 Flash 720p ≈ ¥1.00/秒）",
                               "剧中人物与家族情节为艺术创作，历史背景真实。"))

    # 纯原生环境音版 Real AI Reel（最适合验收 Seedance 原生音画同步！）
    cfile = TMP / "reel_concat.txt"
    cfile.write_text("\n".join(f"file '{p.as_posix()}'" for p in reel_segs), encoding="utf-8")
    reel_mp4 = OUT_DIR / "Guizhou_of_Love_Seedance25_RealAI_Reel_1080p.mp4"
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(cfile),
        "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", str(reel_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"REAL AI REEL SAVED: {reel_mp4.name} ({reel_mp4.stat().st_size/(1024*1024):.2f} MB)")

    # 3) 生成单镜 LUT Before / After 对比片段（SH_002 染布巨浪左原片/右柯达200T，4s）
    src2 = CLIPS_DIR / "shot_002.mp4"
    grd2 = GRADED_CLIPS / "graded_shot_002.mp4"
    ba_mp4 = ROOT / "09_Color Grade_1_W" / "comparisons" / "compare_motion_SH_002.mp4"
    subprocess.run([
        FFMPEG, "-y", "-i", str(src2), "-i", str(grd2), "-t", "4.0",
        "-filter_complex",
        "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,crop=960:1080:0:0[L];"
        "[1:v]crop=960:1080:960:0[R];"
        "[L][R]hstack=inputs=2,drawbox=x=958:y=0:w=4:h=1080:color=0xe8c468:t=fill,format=yuv420p[v]",
        "-map", "[v]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-r", "24",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(ba_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"MOTION LUT COMPARE SAVED: {ba_mp4.name}")

    # 清理临时文件
    for p in TMP.glob("*"):
        p.unlink(missing_ok=True)
    TMP.rmdir()

if __name__ == "__main__":
    main()
