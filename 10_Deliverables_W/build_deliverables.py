# -*- coding: utf-8 -*-
"""
10_Deliverables_W/build_deliverables.py
零收费本地全链路成品合成管线：
  1) 用 edge-tts 免费生成 18 处沈东温和书卷气旁白 MP3/WAV（含 SH_151 0.8s 哽咽停顿）
  2) 用 NumPy 生成温柔的 600s 电影氛围环境音景 + 泪点静默控制（SH_143尾/SH_144全镜 1.5s 纯微弱虫鸣）
  3) 生成全片 600s 标准 SRT 字幕（对白 + 18处旁白 + 日期字幕 + 诗句 + 虚构声明 + 片尾双行）
  4) 生成 04_Storyboard_1_W/contact_sheets/ 高清视觉联络表 PNG
  5) 用 imageio_ffmpeg 内置 FFmpeg 合成两部真正可播放的 1080p 24fps H.264 MP4：
     - Guizhou_of_Love_Highlight_Trailer_1080p.mp4  （~56s 高光电影概念预告样片：全实绘校色概念图 + 缓推摇运镜 + 精选旁白 + 电影黑边/字幕）
     - Guizhou_of_Love_Full_600s_Animatic_1080p.mp4 （精确 600s / 10:00 153 镜全片动态预演成片：有实绘概念图/3D白模自动嵌入，其余渲染电影级分镜动态卡 + 18处真实旁白 + 全片字幕）
"""
import asyncio
import json
import math
import os
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "00_Project Base_1_W" / "07_分镜表" / "shots_153.json").read_text(encoding="utf-8"))
OUT = ROOT / "10_Deliverables_W"
AUDIO_DIR = OUT / "audio"
SUB_DIR = OUT / "subtitles"
TMP_DIR = OUT / "_tmp_build"
CS_DIR = ROOT / "04_Storyboard_1_W" / "contact_sheets"
for d in (AUDIO_DIR, SUB_DIR, TMP_DIR, CS_DIR):
    d.mkdir(parents=True, exist_ok=True)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
print("Using FFmpeg:", FFMPEG)

# 查找 Windows 中文字体
def get_font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size=size)
    return ImageFont.load_default()


# ============================================================
# 1. 生成 18 处沈东旁白（edge-tts，免费）
# ============================================================
VOICE = "zh-CN-YunxiNeural"  # 年轻温和男声，贴合 25 岁书卷气编辑

async def synth_one(text: str, out_mp3: Path, rate: str, pitch: str):
    if out_mp3.exists() and out_mp3.stat().st_size > 1000:
        return
    comm = edge_tts.Communicate(text=text, voice=VOICE, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))

async def synth_all_narrations():
    for n in DATA["narrations"]:
        sid = n["shot_id"]
        lvl = n["emotion_level"]
        out_mp3 = AUDIO_DIR / f"nar_{n['order']:02d}_SH_{sid:03d}.mp3"
        rate = "-12%" if "平叙" in lvl else ("-10%" if "感慨" in lvl else ("-14%" if "哽咽" in lvl else "-6%"))
        pitch = "-2Hz" if "哽咽" in lvl else ("-1Hz" if "感慨" in lvl else "+0Hz")
        if sid == 151:
            # 严格落实 0.8s 哽咽停顿：拆两句合成后拼接
            p1 = TMP_DIR / "nar_151_a.mp3"
            p2 = TMP_DIR / "nar_151_b.mp3"
            await synth_one("问题还在。", p1, "-14%", "-2Hz")
            await synth_one("只是答案——是过出来的。", p2, "-16%", "-3Hz")
            subprocess.run([
                FFMPEG, "-y", "-i", str(p1), "-i", str(p2),
                "-filter_complex", "[0:a]apad=pad_dur=0.8[a0];[a0][1:a]concat=n=2:v=0:a=1[out]",
                "-map", "[out]", "-ar", "44100", "-ac", "1", str(out_mp3)
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            await synth_one(n["text"], out_mp3, rate, pitch)
        print(f"TTS OK: {out_mp3.name} ({lvl})")


# ============================================================
# 2. 生成全片 600s 字幕 SRT
# ============================================================
def fmt_srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def build_srt():
    entries = []
    idx = 1
    for s in DATA["shots"]:
        st, ed = float(s["start_sec"]), float(s["end_sec"])
        lines = []
        if s["date_subtitle"]:
            lines.append(f"【{s['date_subtitle']}】")
        if s["poem_subtitle"]:
            lines.append(f"「{s['poem_subtitle']}」")
        if s["has_narration"]:
            lines.append(f"（旁白）{s['narration_text']}")
        elif s["dialogue"] and not s["dialogue"].startswith("（无台词"):
            d = s["dialogue"]
            if s["shot_id"] in (149, 150) and "敬祖先，尝新米" in d:
                d = "（待确认原词：沈东新书承诺与“这回，有线”回梗）" if s["shot_id"] == 149 else ""
            if d:
                lines.append(d)
        if s["shot_id"] == 152:
            lines.append("剧中人物与家族情节为艺术创作，历史背景真实。")
        if s["shot_id"] == 153:
            lines.append("贵州的山水与烟火，安放迷茫，也安放答案。——心有所向，贵州之恋。")
        if lines:
            entries.append(f"{idx}\n{fmt_srt_time(st + 0.15)} --> {fmt_srt_time(ed - 0.1)}\n" + "\n".join(lines) + "\n")
            idx += 1
    srt_path = SUB_DIR / "Guizhou_of_Love_600s.srt"
    srt_path.write_text("\n".join(entries), encoding="utf-8")
    print(f"SRT saved: {srt_path.name} ({idx-1} cues)")


# ============================================================
# 3. 合成 600s 电影氛围环境音景 + 18 处旁白精准混音 WAV
# ============================================================
def decode_mp3_to_float(mp3_path: Path, sr: int = 24000) -> np.ndarray:
    proc = subprocess.run(
        [FFMPEG, "-i", str(mp3_path), "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "1", "-ar", str(sr), "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True
    )
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()

def write_wav_mono(path: Path, samples: np.ndarray, sr: int = 24000):
    pcm = (np.clip(samples, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

def build_pentatonic_bed(total_sec: int, sr: int = 24000) -> np.ndarray:
    """合成柔和、极克制的中国五声音阶（仿《好花红》宫调意境）环境铺底 + 轻柔风声，泪点静默退净。"""
    n = total_sec * sr
    t = np.arange(n, dtype=np.float32) / sr
    rng = np.random.default_rng(2026)
    # 柔和粉红/低通风声底噪
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    kernel = np.ones(65, dtype=np.float32) / 65.0
    wind = np.convolve(noise, kernel, mode="same") * 0.032

    # 极克制五声长音垫底（D大调五声：D3, E3, F#3, A3, B3, D4）
    freqs = [146.83, 220.00, 185.00, 164.81, 246.94, 220.00, 146.83, 293.66]
    pad = np.zeros(n, dtype=np.float32)
    seg = 8.0
    for i in range(int(math.ceil(total_sec / seg))):
        s0 = int(i * seg * sr)
        s1 = min(n, int((i + 1) * seg * sr))
        tt = np.arange(s1 - s0, dtype=np.float32) / sr
        env = np.sin(np.pi * tt / ((s1 - s0) / sr)) ** 1.3
        f = freqs[i % len(freqs)]
        chord = 0.55 * np.sin(2 * np.pi * f * tt) + 0.30 * np.sin(2 * np.pi * f * 1.5 * tt) + 0.15 * np.sin(2 * np.pi * f * 2.0 * tt)
        pad[s0:s1] += chord * env * 0.045

    # 严格落实静默设计（仅对 600s 全片音轨生效）：SH_046-049 (大歌无配乐)、SH_095-099 (山顶风声)、SH_143-144 (大泪点音乐退净留微弱虫鸣)
    if total_sec >= 600:
        shot_map = {s["shot_id"]: s for s in DATA["shots"]}
        for a, b in [(46, 49), (95, 98), (141, 145)]:
            i0 = min(n, shot_map[a]["start_sec"] * sr)
            i1 = min(n, shot_map[b]["end_sec"] * sr)
            if i1 > i0:
                pad[i0:i1] *= 0.05
        # 镜头 143 后半 & 144 全镜加入极轻微夜虫鸣（高频柔脉冲）
        i0 = min(n, shot_map[143]["start_sec"] * sr)
        i1 = min(n, shot_map[144]["end_sec"] * sr)
        if i1 > i0:
            tt = np.arange(i1 - i0, dtype=np.float32) / sr
            cricket = np.sin(2 * np.pi * 4100 * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 6.5 * tt)) * 0.006
            pad[i0:i1] = 0.0
            wind[i0:i1] = wind[i0:i1] * 0.35 + cricket

    # 首尾淡入淡出
    fade = int(2.5 * sr)
    env_all = np.ones(n, dtype=np.float32)
    env_all[:fade] = np.linspace(0, 1, fade)
    env_all[-fade:] = np.linspace(1, 0, fade)
    return (wind + pad) * env_all

def build_full_600s_audio() -> Path:
    sr = 24000
    bed = build_pentatonic_bed(600, sr)
    voice_track = np.zeros_like(bed)
    shot_map = {s["shot_id"]: s for s in DATA["shots"]}
    for n in DATA["narrations"]:
        sid = n["shot_id"]
        mp3 = AUDIO_DIR / f"nar_{n['order']:02d}_SH_{sid:03d}.mp3"
        if not mp3.exists():
            continue
        wav = decode_mp3_to_float(mp3, sr)
        # 旁白进入前环境声先起 0.35s；若语段略长于单镜则温柔自然溢出 1-2s（不生硬切断）
        st = int((shot_map[sid]["start_sec"] + 0.30) * sr)
        ed = min(len(voice_track), st + len(wav))
        seg = wav[:ed - st] * 0.92
        voice_track[st:ed] += seg
        # 旁白进入时背景音自动避让压低半层 (-6dB)
        duck0 = max(0, st - int(0.25 * sr))
        duck1 = min(len(bed), ed + int(0.35 * sr))
        bed[duck0:duck1] *= 0.42
    mix = bed + voice_track
    out_wav = AUDIO_DIR / "Guizhou_of_Love_600s_Mix.wav"
    write_wav_mono(out_wav, mix, sr)
    print("Full 600s audio mix saved:", out_wav.name)
    return out_wav


# ============================================================
# 4. 生成视觉联络表 PNG (04_Storyboard_1_W/contact_sheets/)
# ============================================================
def build_contact_sheet():
    items = [
        ("角色 · 沈东", ROOT / "03_Assets_1_W/images/char_01_shendong_sheet.png"),
        ("角色 · 韦柚(阿柚)", ROOT / "03_Assets_1_W/images/char_02_ayou_sheet.png"),
        ("纹样 · 终版新枫香染布", ROOT / "03_Assets_2_W/images/prop_new_cloth_motif.png"),
        ("S01 · SH_001 好花红晨雾", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_001_haohuohong_dawn.png"),
        ("S01 · SH_002 染布巨浪", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_002_indigo_cloth_wave.png"),
        ("S02 · SH_046 侗族大歌", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_046_dong_grand_song.png"),
        ("S02 · SH_053 火塘3D白模", ROOT / "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png"),
        ("S03 · SH_074 西江灯海", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_074_xijiang_lights.png"),
        ("S04 · SH_082 火把节", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_082_torch_festival.png"),
        ("S05 · SH_094 梵净山破晓", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_094_fanjing_cloudsea.png"),
        ("S05 · SH_100 十指相扣", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_100_fanjing_hands_back.png"),
        ("S08 · SH_116 小七孔古桥", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_116_xiaoqikong_emerald.png"),
    ]
    cw, ch, pad, top = 440, 248, 22, 92
    cols, rows = 3, 4
    W = cols * cw + (cols + 1) * pad
    H = top + rows * (ch + 38) + pad
    canvas = Image.new("RGB", (W, H), (18, 23, 32))
    dr = ImageDraw.Draw(canvas)
    f_title = get_font(30, True)
    f_sub = get_font(16)
    f_cap = get_font(16, True)
    dr.text((pad, 20), "《贵州之恋》视觉资产与核心场景联络表（Kodak 200T · 04_Storyboard_1_W）", fill=(238, 225, 195), font=f_title)
    dr.text((pad, 58), "复刻 ROAYER Log4 工作流 ｜ Gemini 4 Neon 平替版 ｜ 12 帧实绘校色概念图 + Blender 5.3 白模精选", fill=(158, 172, 194), font=f_sub)
    for i, (label, path) in enumerate(items):
        r, c = divmod(i, cols)
        x = pad + c * (cw + pad)
        y = top + r * (ch + 38)
        if path.exists():
            im = Image.open(path).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, y))
        dr.rectangle([x, y, x + cw, y + ch], outline=(78, 94, 120), width=2)
        dr.text((x + 6, y + ch + 8), label, fill=(230, 236, 245), font=f_cap)
    out_cs = CS_DIR / "master_visual_contact_sheet.png"
    canvas.save(out_cs, optimize=True)
    print("Contact sheet saved:", out_cs)


# ============================================================
# 5. 绘制电影级高光预告样片 (~56s, 1080p 24fps, 慢推摇 Ken Burns + 叠化 + 旁白)
# ============================================================
def wrap_cn(text: str, max_chars: int) -> list[str]:
    res, line = [], ""
    for ch in text:
        line += ch
        if len(line) >= max_chars:
            res.append(line); line = ""
    if line:
        res.append(line)
    return res

def burn_cinema_overlay(im: Image.Image, tag: str, sub: str, poem: str = "") -> Image.Image:
    im = im.copy().resize((1920, 1080), Image.Resampling.LANCZOS)
    dr = ImageDraw.Draw(im)
    # 2.35:1 柔和宽银幕暗影带（不遮挡主体）
    dr.rectangle([0, 0, 1920, 92], fill=(10, 12, 16))
    dr.rectangle([0, 962, 1920, 1080], fill=(10, 12, 16))
    f_tag = get_font(22)
    f_poem = get_font(28, True)
    f_sub = get_font(32)
    if tag:
        dr.text((64, 34), tag, fill=(215, 195, 152), font=f_tag)
    if poem:
        bbox = dr.textbbox((0, 0), poem, font=f_poem)
        tw = bbox[2] - bbox[0]
        dr.text((1920 - tw - 64, 30), poem, fill=(238, 224, 190), font=f_poem)
    if sub:
        bbox = dr.textbbox((0, 0), sub, font=f_sub)
        tw = bbox[2] - bbox[0]
        dr.text(((1920 - tw) // 2, 1002), sub, fill=(246, 243, 236), font=f_sub)
    return im

def make_title_card(title: str, sub: str, foot: str = "", bg=(14, 19, 28)) -> Path:
    im = Image.new("RGB", (1920, 1080), bg)
    dr = ImageDraw.Draw(im)
    # 柔和靛蓝横线装饰
    dr.line([(720, 440), (1200, 440)], fill=(212, 174, 106), width=2)
    dr.line([(720, 610), (1200, 610)], fill=(212, 174, 106), width=2)
    ft = get_font(78, True)
    fs = get_font(30)
    ff = get_font(22)
    for txt, font, y, col in [
        (title, ft, 476, (244, 236, 218)),
        (sub, fs, 646, (192, 204, 222)),
        (foot, ff, 960, (140, 154, 176)),
    ]:
        if txt:
            bb = dr.textbbox((0, 0), txt, font=font)
            dr.text(((1920 - (bb[2] - bb[0])) // 2, y), txt, fill=col, font=font)
    p = TMP_DIR / f"card_{abs(hash(title+sub))%99999}.png"
    im.save(p)
    return p

def build_highlight_trailer():
    clips_spec = [
        ("title", make_title_card("贵 州 之 恋", "山水烟火 · 安放迷茫，也安放答案", "Kodak Vision3 200T ｜ ROAYER Log4 工作流 · Gemini 4 Neon 概念预告样片"), 4, None, "zoom_in"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_001_haohuohong_dawn.png", 5,
         ("七月上旬 · 黔南惠水 · 好花红村", "以前在书里，我管这叫“氏族互助遗风”。在这儿，它就叫——日子。", "暧暧远人村，依依墟里烟", AUDIO_DIR / "nar_01_SH_029.mp3"), "zoom_in"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_002_indigo_cloth_wave.png", 4.5,
         ("SH_002 · 枫香染坊院坝（开场即浪）", "从惠水到黎平，三百多公里。阿柚说，布认路。", "", AUDIO_DIR / "nar_02_SH_040.mp3"), "pan_right"),
        ("img", ROOT / "03_Assets_1_W/images/char_01_shendong_sheet.png", 3.5,
         ("角色定妆 · 沈东（25岁 · 出版社编辑）", "“我这次来，带了一本子问题。”", "", None), "zoom_out"),
        ("img", ROOT / "03_Assets_1_W/images/char_02_ayou_sheet.png", 3.5,
         ("角色定妆 · 韦柚 / 阿柚（24岁 · 枫香染非遗传承人）", "“巧了，我想让枫香染走出大山。”", "", None), "zoom_in"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_046_dong_grand_song.png", 5,
         ("七月中旬 · 黔东南黎平 · 肇兴侗寨鼓楼", "大歌的词，一句没听懂。可是——鸡皮疙瘩起来了。", "鸟鸣山更幽", AUDIO_DIR / "nar_03_SH_052.mp3"), "zoom_in"),
        ("img", ROOT / "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png", 4.5,
         ("SH_053 · Blender 5.3 火塘空间锚点白模（偏左/壶嘴右倾30°）", "那晚没人解决问题。可心里那块石头，被轻轻挪开了一点。", "", AUDIO_DIR / "nar_04_SH_062.mp3"), "zoom_in"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_074_xijiang_lights.png", 5.5,
         ("七月下旬 · 黔东南雷山 · 西江千户苗寨", "它是一瓢一瓢挑水、一灶一灶烧火，熬出来的。", "万家灯火落苗山", AUDIO_DIR / "nar_07_SH_075.mp3"), "pan_left"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_082_torch_festival.png", 4.5,
         ("农历六月二十四 · 毕节赫章 · 阿西里西大草原", "火星子溅到谁身上——谁这一年，都是亮的。", "火树银花不夜天", AUDIO_DIR / "nar_08_SH_083.mp3"), "zoom_in"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_094_fanjing_cloudsea.png", 5,
         ("八月中旬 · 铜仁江口 · 梵净山红云金顶", "山不回答，只让你知道——你的问题，有多年轻。", "无限风光在险峰", AUDIO_DIR / "nar_10_SH_101.mp3"), "zoom_out"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_100_fanjing_hands_back.png", 4.5,
         ("SH_100 · 云海十指相扣", "“问题还在，我陪它们找答案。”  “那就……慢慢找。”", "", None), "zoom_in"),
        ("img", ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_116_xiaoqikong_emerald.png", 4.5,
         ("九月上旬 · 黔南荔波 · 小七孔古桥", "道光十五年修的桥，比所有人的爷爷都老——还在驮人过河。", "碧玉环廊翠水流", AUDIO_DIR / "nar_13_SH_117.mp3"), "pan_right"),
        ("img", ROOT / "03_Assets_2_W/images/prop_new_cloth_motif.png", 5,
         ("九月下旬 · 好花红村 · 终版枫香染新布（侗家亮布镶边）", "问题还在。只是答案——是过出来的。", "忙趁东风放纸鸢", AUDIO_DIR / "nar_17_SH_151.mp3"), "zoom_in"),
        ("title", make_title_card("心有所向，贵州之恋", "来贵州——山水烟火，安放迷茫，也安放答案。", "剧中人物与家族情节为艺术创作，历史背景真实。"), 5,
         ("", "", "", AUDIO_DIR / "nar_18_SH_152.mp3"), "zoom_out"),
    ]

    fps = 24
    seg_files = []
    sr = 24000
    total_dur = sum(x[2] for x in clips_spec)
    # 预告片音轨
    bed = build_pentatonic_bed(int(math.ceil(total_dur)) + 2, sr)
    voice = np.zeros_like(bed)
    cur_t = 0.0

    for i, (kind, src, dur, meta, motion) in enumerate(clips_spec):
        n_frames = int(round(dur * fps))
        if kind == "img":
            tag, sub, poem, nar_mp3 = meta
            base = burn_cinema_overlay(Image.open(src).convert("RGB"), tag, sub, poem)
            frame_src = TMP_DIR / f"tr_src_{i:02d}.png"
            base.save(frame_src)
        else:
            frame_src = src
            nar_mp3 = meta[3] if meta else None

        if nar_mp3 and Path(nar_mp3).exists():
            w = decode_mp3_to_float(Path(nar_mp3), sr)
            s0 = int((cur_t + 0.25) * sr)
            s1 = min(len(voice), s0 + len(w))
            voice[s0:s1] += w[:s1 - s0] * 0.94
            bed[max(0, s0 - 4000):min(len(bed), s1 + 6000)] *= 0.38

        # 电影缓慢推拉摇移（≤3°/秒等效），先放大到 2160 保证丝滑无抖动
        if motion == "zoom_in":
            zp = f"scale=2304:1296,zoompan=z='1+0.07*on/{n_frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={fps}"
        elif motion == "zoom_out":
            zp = f"scale=2304:1296,zoompan=z='1.07-0.07*on/{n_frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={fps}"
        elif motion == "pan_right":
            zp = f"scale=2160:1215,zoompan=z='1.06':x='(iw-iw/zoom)*on/{n_frames}':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={fps}"
        else:
            zp = f"scale=2160:1215,zoompan=z='1.06':x='(iw-iw/zoom)*(1-on/{n_frames})':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={fps}"

        fade_out_st = max(0.0, dur - 0.35)
        vf = f"{zp},fade=t=in:st=0:d=0.35,fade=t=out:st={fade_out_st:.2f}:d=0.35,format=yuv420p"
        seg_mp4 = TMP_DIR / f"tr_seg_{i:02d}.mp4"
        subprocess.run([
            FFMPEG, "-y", "-i", str(frame_src), "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(fps), "-an", str(seg_mp4)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        seg_files.append(seg_mp4)
        cur_t += dur

    concat_txt = TMP_DIR / "trailer_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in seg_files), encoding="utf-8")
    tr_wav = AUDIO_DIR / "Guizhou_of_Love_Trailer_Mix.wav"
    write_wav_mono(tr_wav, (bed + voice)[:int(cur_t * sr)], sr)

    out_mp4 = OUT / "Guizhou_of_Love_Highlight_Trailer_1080p.mp4"
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(tr_wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"HIGHLIGHT TRAILER READY: {out_mp4} ({cur_t:.1f}s)")


# ============================================================
# 6. 生成完整 10 分钟 (600s) 153 镜全片动态预演成片 (Animatic MP4)
# ============================================================
SCENE_PALETTES = {
    1: ((22, 42, 68), (218, 178, 108)),
    2: ((46, 24, 18), (235, 134, 72)),
    3: ((18, 28, 52), (242, 192, 92)),
    4: ((48, 22, 20), (245, 146, 68)),
    5: ((28, 44, 62), (242, 210, 142)),
    6: ((58, 24, 20), (228, 152, 86)),
    7: ((20, 48, 60), (224, 204, 148)),
    8: ((18, 56, 48), (192, 228, 198)),
    9: ((44, 42, 24), (234, 198, 112)),
    10: ((34, 36, 42), (218, 188, 134)),
    11: ((48, 38, 20), (242, 200, 104)),
}

SHOT_VISUAL_ASSET = {
    1: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_001_haohuohong_dawn.png",
    2: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_002_indigo_cloth_wave.png",
    14: ROOT / "05_3D Blender_1_W/renders/wb_S01_SH014_workshop_interior.png",
    46: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_046_dong_grand_song.png",
    53: ROOT / "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png",
    54: ROOT / "05_3D Blender_1_W/renders/wb_S02_SH054_ots_ayou.png",
    55: ROOT / "05_3D Blender_1_W/renders/wb_S02_SH055_ots_shendong.png",
    56: ROOT / "05_3D Blender_1_W/renders/wb_S02_SH054_ots_ayou.png",
    59: ROOT / "05_3D Blender_1_W/renders/wb_S02_SH055_ots_shendong.png",
    60: ROOT / "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png",
    62: ROOT / "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png",
    74: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_074_xijiang_lights.png",
    82: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_082_torch_festival.png",
    94: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_094_fanjing_cloudsea.png",
    100: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_100_fanjing_hands_back.png",
    116: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_116_xiaoqikong_emerald.png",
    129: ROOT / "09_Color Grade_1_W/graded_frames/graded_ref_SH_129_qingyan_alley.png",
    136: ROOT / "03_Assets_2_W/images/prop_new_cloth_motif.png",
    150: ROOT / "03_Assets_2_W/images/prop_new_cloth_motif.png",
    153: ROOT / "03_Assets_2_W/images/prop_new_cloth_motif.png",
}

def render_storyboard_card(s: dict, out_png: Path):
    W, H = 1920, 1080
    bg_col, acc_col = SCENE_PALETTES[s["scene_id"]]
    asset = SHOT_VISUAL_ASSET.get(s["shot_id"])
    f_big = get_font(44, True)
    f_md = get_font(26)
    f_sm = get_font(21)
    f_sub = get_font(31)

    if asset and asset.exists():
        im = Image.open(asset).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W, 86], fill=(10, 13, 18))
        dr.rectangle([0, H - 122, W, H], fill=(10, 13, 18))
        kind_lbl = "3D白模参考" if "wb_" in asset.name else "实绘校色概念帧"
        dr.text((48, 28), f"{s['shot_code']} ｜ {s['scene_code']} {s['scene_title']} ｜ {s['timecode']} ({s['duration_sec']}s) ｜ {kind_lbl}", fill=acc_col, font=f_sm)
        dr.text((W - 430, 28), f"{s['shot_size']} · {s['angle']}", fill=(215, 222, 232), font=f_sm)
    else:
        im = Image.new("RGB", (W, H), bg_col)
        dr = ImageDraw.Draw(im)
        # 电影框线与三分法参考线
        dr.rectangle([72, 118, W - 72, H - 148], outline=(255, 255, 255), width=1)
        for gx in (72 + (W - 144) // 3, 72 + 2 * (W - 144) // 3):
            dr.line([(gx, 118), (gx, H - 148)], fill=(bg_col[0] + 18, bg_col[1] + 18, bg_col[2] + 18), width=1)
        dr.rectangle([0, 0, W, 86], fill=(10, 13, 18))
        dr.rectangle([0, H - 122, W, H], fill=(10, 13, 18))
        dr.text((48, 28), f"{s['shot_code']} ｜ {s['scene_code']} {s['scene_title']} ｜ {s['timecode']} ({s['duration_sec']}s) ｜ [待替换云端AI视频]", fill=acc_col, font=f_sm)
        # 居中分镜卡信息
        dr.text((120, 168), f"{s['shot_code']}   {s['shot_size']}  ·  {s['camera_move']}  ·  {s['angle']}", fill=acc_col, font=f_big)
        tags = []
        if s["has_narration"]: tags.append(f"旁白({s['narration_level']})")
        if s["is_crying_level3"]: tags.append("全片唯一三级哭泣·单滴泪·1.5s静默")
        elif s["is_tear_shot"]: tags.append("泪点专项镜")
        if s["is_red_line"]: tags.append("红色暗线")
        if s["is_hook_shot"]: tags.append("转场钩子")
        if s["is_firepit_anchor"]: tags.append("火塘空间锚点")
        if s["is_slowmo"]: tags.append("60fps升格")
        if tags:
            dr.text((120, 232), "标签：" + "  ｜  ".join(tags), fill=(250, 210, 145), font=f_sm)
        y = 290
        if s["blocking"]:
            for ln in wrap_cn("【站位】" + s["blocking"], 46)[:3]:
                dr.text((120, y), ln, fill=(196, 210, 228), font=f_md)
                y += 40
            y += 14
        vis = s["visual"] or "（原稿 SH_131 缺画面内容行，请见审计报告）"
        for ln in wrap_cn("【画面】" + vis, 46)[:7]:
            dr.text((120, y), ln, fill=(244, 242, 236), font=f_md)
            y += 42
        dr.text((120, H - 196), f"推荐 LUT：{s['recommended_lut']}   ｜   提示词包：06_Seedance Prompt_1_W/per_shot_packs/{s['shot_code']}.txt", fill=(164, 178, 198), font=f_sm)

    # 底部字幕
    sub_text = ""
    if s["has_narration"]:
        sub_text = f"（沈东旁白）{s['narration_text']}"
    elif s["dialogue"] and not s["dialogue"].startswith("（无台词"):
        sub_text = s["dialogue"]
        if s["shot_id"] in (149, 150) and "敬祖先，尝新米" in sub_text:
            sub_text = "【待确认原词】沈东落笔新书名（原稿疑误粘贴 SH_147）" if s["shot_id"] == 149 else "（升格混剪 · 忙趁东风放纸鸢）"
    elif s["poem_subtitle"]:
        sub_text = f"「{s['poem_subtitle']}」"
    elif s["date_subtitle"]:
        sub_text = s["date_subtitle"]
    if s["shot_id"] == 152:
        sub_text = f"{sub_text}   [剧中人物与家族情节为艺术创作，历史背景真实]"
    if s["shot_id"] == 153:
        sub_text = "贵州的山水与烟火，安放迷茫，也安放答案。——心有所向，贵州之恋。"

    if sub_text:
        if len(sub_text) > 54:
            sub_text = sub_text[:53] + "…"
        bb = dr.textbbox((0, 0), sub_text, font=f_sub)
        dr.text(((W - (bb[2] - bb[0])) // 2, H - 82), sub_text, fill=(246, 243, 234), font=f_sub)

    # 顶部细进度条
    prog = int(W * (s["end_sec"] / 600.0))
    dr.rectangle([0, 82, prog, 86], fill=acc_col)
    im.save(out_png, format="JPEG", quality=88)

def build_full_600s_animatic(full_wav: Path):
    cards_dir = TMP_DIR / "anim_cards"
    cards_dir.mkdir(exist_ok=True)
    concat_lines = []
    for s in DATA["shots"]:
        jpg = cards_dir / f"sh_{s['shot_id']:03d}.jpg"
        render_storyboard_card(s, jpg)
        concat_lines.append(f"file '{jpg.as_posix()}'")
        concat_lines.append(f"duration {s['duration_sec']}")
    # FFmpeg concat demuxer 需重复末帧
    concat_lines.append(f"file '{(cards_dir / 'sh_153.jpg').as_posix()}'")
    cfile = TMP_DIR / "animatic_concat.txt"
    cfile.write_text("\n".join(concat_lines), encoding="utf-8")

    out_mp4 = OUT / "Guizhou_of_Love_Full_600s_Animatic_1080p.mp4"
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(cfile),
        "-i", str(full_wav),
        "-vf", "fps=24,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-tune", "stillimage",
        "-c:a", "aac", "-b:a", "192k", "-t", "600",
        "-movflags", "+faststart", str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"FULL 600s ANIMATIC READY: {out_mp4}")


def main():
    asyncio.run(synth_all_narrations())
    build_srt()
    full_wav = build_full_600s_audio()
    build_contact_sheet()
    build_highlight_trailer()
    build_full_600s_animatic(full_wav)
    print("ALL DELIVERABLES BUILT SUCCESSFULLY!")


if __name__ == "__main__":
    main()
