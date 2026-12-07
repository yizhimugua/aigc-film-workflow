# -*- coding: utf-8 -*-
"""
生成两个严格区分职责的离线交互式 HTML 画布（复刻 ROAYER 03:28 & 03:51）：
  1) 00_MIRO_1_W/miro_asset_board.html          — 【只存放资产，不跑生成】可缩放/拖拽点阵白板
  2) Production_Canvas_W/production_canvas.html — 【接入模型·真正的工作区】153镜 05→06→07→08→云端→09 节点工作台
全部数据直接内联，Windows 双击 file:// 秒开，无任何 CORS 或外部 CDN 依赖。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def _load_or_sample(primary: Path, fallback: Path, default):
    if primary.exists():
        return json.loads(primary.read_text(encoding="utf-8"))
    if fallback.exists():
        return json.loads(fallback.read_text(encoding="utf-8"))
    return default

SHOTS_DATA = _load_or_sample(
    ROOT / "00_Project Base_1_W" / "07_分镜表" / "shots_153.json",
    ROOT / "00_Project Base_1_W" / "07_分镜表" / "shots_sample.example.json",
    {"shots": []},
)
PROMPTS_DATA = _load_or_sample(
    ROOT / "06_Seedance Prompt_1_W" / "all_153_prompts.json",
    ROOT / "06_Seedance Prompt_1_W" / "sample_prompts.example.json",
    [],
)
MANIFEST = _load_or_sample(
    ROOT / "07_Video Reference_1_W" / "reference_manifest.json",
    ROOT / "07_Video Reference_1_W" / "reference_manifest.example.json",
    {},
)
PROPS = _load_or_sample(
    ROOT / "00_Project Base_1_W" / "03_道具资产" / "props.json",
    ROOT / "00_Project Base_1_W" / "03_道具资产" / "props.example.json",
    [],
)

prompt_by_id = {p["shot_id"]: p for p in PROMPTS_DATA}

# 检测实际已存在的图片（相对 html 所在子目录用 ../ ）
def rel_if_exists(rel_path: str) -> str:
    if not rel_path:
        return ""
    if (ROOT / rel_path).exists():
        return "../" + rel_path.replace("\\", "/")
    return ""

# 为每个镜头组装前端紧凑数据
ui_shots = []
for s in SHOTS_DATA["shots"]:
    sid = s["shot_id"]
    p = prompt_by_id[sid]
    ref_rel = p["concept_ref_image"]
    ref_url = rel_if_exists(ref_rel)
    wb_url = rel_if_exists(p["blender_whitebox_image"])
    line_url = ""
    graded_url = ""
    comp_url = ""
    if ref_rel:
        stem = Path(ref_rel).stem
        fname = Path(ref_rel).name
        line_url = rel_if_exists(f"08_Nano Reference_1_W/lineart_4k/line4k_{stem}.png")
        graded_url = rel_if_exists(f"09_Color Grade_1_W/graded_frames/graded_{fname}")
        comp_url = rel_if_exists(f"09_Color Grade_1_W/comparisons/compare_{fname}")
    elif p["blender_whitebox_image"]:
        stem = Path(p["blender_whitebox_image"]).stem
        line_url = rel_if_exists(f"08_Nano Reference_1_W/lineart_4k/line4k_{stem}.png")

    clip_url = rel_if_exists(f"06_Seedance Prompt_1_W/Seedance_Clips/shot_{sid:03d}.mp4")

    # 情绪强度估值 (10-100) 用于绘制情绪曲线
    emo = {1: 28, 2: 52, 3: 58, 4: 72, 5: 90, 6: 54, 7: 66, 8: 48, 9: 44, 10: 42, 11: 76}[s["scene_id"]]
    if sid in (49,): emo = 72
    if sid in (55, 56): emo = 74
    if sid in (57, 58, 59): emo = 84
    if sid in (96, 98, 99, 100): emo = 96
    if sid in (141, 142, 143): emo = 94
    if sid == 144: emo = 100
    if sid in (151, 152, 153): emo = 82

    ui_shots.append({
        "id": sid,
        "code": s["shot_code"],
        "sc": s["scene_id"],
        "sc_code": s["scene_code"],
        "sc_title": s["scene_title"],
        "tc": s["timecode"],
        "start": s["start_sec"],
        "dur": s["duration_sec"],
        "size": s["shot_size"],
        "move": s["camera_move"],
        "angle": s["angle"],
        "block": s["blocking"],
        "vis": s["visual"],
        "dlg": s["dialogue"],
        "nar": s["narration_text"],
        "nar_lvl": s["narration_level"],
        "poem": s["poem_subtitle"],
        "date": s["date_subtitle"],
        "tear": s["is_tear_shot"],
        "cry3": s["is_crying_level3"],
        "red": s["is_red_line"],
        "hook": s["is_hook_shot"],
        "fire": s["is_firepit_anchor"],
        "slow": s["is_slowmo"],
        "hand": s["is_hand_closeup"],
        "lut": s["recommended_lut"],
        "flags": s["audit_flags"],
        "ref": ref_url,
        "wb": wb_url,
        "line": line_url,
        "graded": graded_url,
        "comp": comp_url,
        "clip": clip_url,
        "p_cloud": p["cloud_api_prompt"],
        "p_neg": p["negative_prompt"],
        "p_nano": p["nano_4k_prompt"],
        "p_full": p["full_v2_prompt"],
        "emo": emo,
    })

# ------------------------------------------------------------
# 1. 生成 00_MIRO_1_W/miro_asset_board.html（暖纸点阵纯资产画布）
# ------------------------------------------------------------
wb_cards = [
    ("wb_S01_SH002_cloth_wave.png", "S01 · SH_002 染坊布浪全景", "院坝3排晾布架与风浪弧度"),
    ("wb_S01_SH014_workshop_interior.png", "S01 · SH_014 染坊内景纵深", "左染缸 · 右条案 · 铜锅"),
    ("wb_S01_TOP_axis_plan.png", "S01 · 俯视空间与180°轴线", "红线标示双人轴线"),
    ("wb_S02_SH053_firepit_master.png", "S02 · SH_053 火塘全景锚点", "火塘偏左 · 壶嘴右倾30° · 暖红齐膝光"),
    ("wb_S02_SH054_ots_ayou.png", "S02 · SH_054 过肩拍阿柚", "越过沈东左肩 · 不越轴"),
    ("wb_S02_SH055_ots_shendong.png", "S02 · SH_055 过肩拍沈东", "越过阿柚右肩 · 不越轴"),
    ("wb_S02_TOP_180axis_plan.png", "S02 · 火塘180°轴线俯视图", "绿块为53/54/55三机位"),
    ("wb_S05_SH094_summit_wide.png", "S05 · SH_094 梵净山金顶俯视", "双峰孤柱 · 天桥 · 蘑菇石"),
    ("wb_S05_SH100_cloudsea_back.png", "S05 · SH_100 云海双人背影", "右下三分线 · 沈东左/阿柚右"),
]

ref_cards = [
    ("SH_001", "院线主海报 · 晨雾丁达尔光", "16:9 NotoSerifSC + 暗朱砂黔印", "10_Deliverables_W/posters/Guizhou_of_Love_Poster_Dawn_16x9.png", "海报示例"),
    ("SH_002", "院线海报 · 枫香染布掀浪", "竖排东方非遗美学构图", "10_Deliverables_W/posters/Guizhou_of_Love_Poster_Wave_16x9.png", "海报示例"),
    ("SH_012", "农家书屋初遇", "待补齐（5h配额重置后）", "07_Video Reference_1_W/images/ref_SH_012_bookstore_meet.png", "HTTP 503 待补"),
    ("SH_040", "肇兴侗寨晨雾航拍", "待补齐（5h配额重置后）", "07_Video Reference_1_W/images/ref_SH_040_zhaoxing_mist.png", "HTTP 503 待补"),
    ("SH_046", "肇兴鼓楼侗族大歌", "注：远景后排有少量男性歌者待精修", "07_Video Reference_1_W/images/ref_SH_046_dong_grand_song.png", "已出图·可微调"),
    ("SH_053", "肇兴深夜火塘夜谈", "待补概念图（已有Blender 3D白模）", "07_Video Reference_1_W/images/ref_SH_053_firepit_talk.png", "HTTP 503 待补"),
    ("SH_074", "西江千户苗寨万家灯海", "冷夜空 × 暖金灯海对比", "07_Video Reference_1_W/images/ref_SH_074_xijiang_lights.png", ""),
    ("SH_082", "阿西里西彝族火把节", "庄重仪式 · 严禁打花脸", "07_Video Reference_1_W/images/ref_SH_082_torch_festival.png", ""),
    ("SH_094", "梵净山红云金顶破晓", "万顷云海 · 丁达尔金光", "07_Video Reference_1_W/images/ref_SH_094_fanjing_cloudsea.png", ""),
    ("SH_100", "院线海报 · 云海背影定格", "右上留白避让人物头部", "10_Deliverables_W/posters/Guizhou_of_Love_Poster_CloudSea_16x9.png", "海报示例"),
    ("SH_102", "赤水丹霞黄昏赤壁", "待补齐（配额耗尽）", "07_Video Reference_1_W/images/ref_SH_102_chishui_danxia.png", "HTTP 429 待补"),
    ("SH_110", "黄果树瀑布丰水期彩虹", "待补齐（5h配额重置后）", "07_Video Reference_1_W/images/ref_SH_110_huangguoshu_rainbow.png", "HTTP 503 待补"),
    ("SH_116", "荔波小七孔古桥", "翡翠绿溪水 · 午后柔光", "07_Video Reference_1_W/images/ref_SH_116_xiaoqikong_emerald.png", ""),
    ("SH_122", "万峰林秋日黄昏", "待补齐（5h配额重置后）", "07_Video Reference_1_W/images/ref_SH_122_wanfenglin_autumn.png", "HTTP 503 待补"),
    ("SH_129", "青岩古镇背街石巷", "⚠️质检：左侧多1名相似男性需重绘", "07_Video Reference_1_W/images/ref_SH_129_qingyan_alley.png", "需重绘"),
    ("SH_144", "箱底旧布落泪（大泪点）", "待补齐（配额耗尽）", "07_Video Reference_1_W/images/ref_SH_144_old_cloth_tear.png", "HTTP 429 待补"),
    ("SH_151", "终幕好花红秋收闭环", "待补齐（配额耗尽）", "07_Video Reference_1_W/images/ref_SH_151_finale_haohuohong_autumn.png", "HTTP 429 待补"),
]

comp_files = sorted((ROOT / "09_Color Grade_1_W" / "comparisons").glob("compare_*.png"))
line_files = sorted((ROOT / "08_Nano Reference_1_W" / "lineart_4k").glob("line4k_*.png"))

def card_img_html(rel_path, title, sub, badge=""):
    url = rel_if_exists(rel_path)
    badge_html = f'<span class="tag warn">{badge}</span>' if badge else '<span class="tag ok">已入库</span>'
    if url:
        return f'''<div class="card" onclick="openLightbox('{url}','{title} · {sub}')">
          <div class="thumb"><img src="{url}" loading="lazy" alt="{title}"></div>
          <div class="meta"><div class="row"><strong>{title}</strong>{badge_html}</div><p>{sub}</p></div>
        </div>'''
    return f'''<div class="card pending">
      <div class="thumb empty"><span>⏳ {badge or '待补齐'}</span><small>{title}</small></div>
      <div class="meta"><div class="row"><strong>{title}</strong>{badge_html}</div><p>{sub}</p></div>
    </div>'''

miro_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>00_MIRO_1_W｜《贵州之恋》纯资产画布（只存资产 · 不跑生成）</title>
<style>
  :root {{
    --bg: #f5f2eb; --dot: #d6cfc2; --ink: #1e2430; --muted: #5a6270;
    --indigo: #1f3c68; --gold: #b88428; --card: #ffffff; --border: #e1dacd;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: "Microsoft YaHei", "PingFang SC", system-ui, sans-serif;
    background: var(--bg); color: var(--ink);
    background-image: radial-gradient(var(--dot) 1.2px, transparent 1.2px);
    background-size: 22px 22px;
  }}
  header {{
    position: sticky; top: 0; z-index: 50; display: flex; flex-wrap: wrap; align-items: center;
    justify-content: space-between; gap: 12px; padding: 12px 24px;
    background: rgba(255,255,255,0.94); backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border); box-shadow: 0 2px 12px rgba(25,35,55,0.06);
  }}
  .brand {{ display: flex; align-items: center; gap: 12px; }}
  .pill {{ background: var(--indigo); color: #fff; font-size: 12px; padding: 4px 10px; border-radius: 999px; font-weight: 600; }}
  .rule-pill {{ background: #fef3dc; color: #8c5a08; border: 1px solid #ecc97e; font-size: 12px; padding: 4px 10px; border-radius: 999px; font-weight: 600; }}
  h1 {{ margin: 0; font-size: 18px; letter-spacing: 0.5px; }}
  nav {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  nav a, .btn {{
    text-decoration: none; color: var(--ink); background: #f2eee6; border: 1px solid var(--border);
    padding: 6px 12px; border-radius: 8px; font-size: 13px; cursor: pointer; font-weight: 500;
  }}
  nav a:hover, .btn:hover {{ background: var(--indigo); color: #fff; border-color: var(--indigo); }}
  .btn.primary {{ background: var(--gold); color: #fff; border-color: var(--gold); }}
  main {{ max-width: 1480px; margin: 0 auto; padding: 24px; }}
  section {{
    background: rgba(255,255,255,0.82); border: 1px solid var(--border); border-radius: 16px;
    padding: 20px 22px; margin-bottom: 24px; box-shadow: 0 4px 18px rgba(30,36,48,0.04);
  }}
  section h2 {{
    margin: 0 0 6px; font-size: 17px; color: var(--indigo); display: flex; align-items: center; gap: 8px;
  }}
  section .desc {{ margin: 0 0 16px; font-size: 13px; color: var(--muted); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }}
  .grid.wide {{ grid-template-columns: repeat(auto-fill, minmax(400px, 1fr)); }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; overflow: hidden;
    cursor: pointer; transition: transform .16s ease, box-shadow .16s ease;
  }}
  .card:hover {{ transform: translateY(-3px); box-shadow: 0 10px 24px rgba(31,60,104,0.12); }}
  .card.pending {{ opacity: .82; border-style: dashed; cursor: default; }}
  .card.pending:hover {{ transform: none; box-shadow: none; }}
  .thumb {{ aspect-ratio: 16/9; background: #e9e4da; overflow: hidden; display: flex; align-items: center; justify-content: center; }}
  .thumb img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .thumb.empty {{ flex-direction: column; gap: 6px; color: #7a6f5c; font-size: 14px; padding: 12px; text-align: center; }}
  .meta {{ padding: 11px 14px; }}
  .meta .row {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 14px; }}
  .meta p {{ margin: 5px 0 0; font-size: 12px; color: var(--muted); line-height: 1.5; }}
  .tag {{ font-size: 11px; padding: 2px 7px; border-radius: 999px; white-space: nowrap; font-weight: 600; }}
  .tag.ok {{ background: #e3f4ea; color: #196b3d; }}
  .tag.warn {{ background: #fdf0d5; color: #9a5b00; }}
  .palette {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 12px; }}
  .swatch {{ border-radius: 10px; overflow: hidden; border: 1px solid var(--border); background: #fff; }}
  .swatch .col {{ height: 64px; }}
  .swatch .info {{ padding: 8px 10px; font-size: 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; background: #fff; border-radius: 10px; overflow: hidden; }}
  th, td {{ padding: 9px 12px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
  th {{ background: #f3efe7; color: var(--indigo); font-weight: 600; }}
  #lightbox {{
    display: none; position: fixed; inset: 0; z-index: 999; background: rgba(15,20,30,0.92);
    align-items: center; justify-content: center; flex-direction: column; padding: 24px;
  }}
  #lightbox.show {{ display: flex; }}
  #lightbox img {{ max-width: 94vw; max-height: 82vh; border-radius: 8px; box-shadow: 0 20px 60px rgba(0,0,0,0.5); }}
  #lightbox p {{ color: #f1ede4; margin: 12px 0 0; font-size: 14px; }}
  #lightbox .close {{ position: fixed; top: 18px; right: 24px; color: #fff; font-size: 28px; cursor: pointer; background: rgba(255,255,255,0.12); width: 42px; height: 42px; border-radius: 50%; display:flex; align-items:center; justify-content:center; }}
  .zoom-bar {{ display: flex; align-items: center; gap: 6px; }}
  #boardWrap {{ transform-origin: top center; transition: transform .15s ease; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <span class="pill">00_MIRO_1_W</span>
    <h1>《贵州之恋》纯资产画布</h1>
    <span class="rule-pill">📌 复刻 ROAYER 03:28 铁律：只存放资产 · 不跑生成</span>
  </div>
  <nav>
    <a href="#chars">角色定妆</a>
    <a href="#props">道具与纹样</a>
    <a href="#scenes">11场景概念板</a>
    <a href="#blender">Blender 3D白模</a>
    <a href="#lineart">4K 线稿</a>
    <a href="#color">柯达200T色板与LUT</a>
    <a class="btn primary" href="../Production_Canvas_W/production_canvas.html">前往生产工作台 →</a>
  </nav>
  <div class="zoom-bar">
    <button class="btn" onclick="setZoom(-0.1)">－</button>
    <span id="zoomLabel" style="font-size:12px;min-width:42px;text-align:center;">100%</span>
    <button class="btn" onclick="setZoom(0.1)">＋</button>
    <button class="btn" onclick="resetZoom()">归位</button>
  </div>
</header>
<main id="boardWrap">
  <section id="chars">
    <h2>一、角色定妆卡（03_Assets_1_W &amp; 03_Assets_2_W 拆半管理）</h2>
    <p class="desc">双人同框 180° 轴线：<strong>沈东恒左（高半头）、韦柚恒右</strong>；祖孙同框：<strong>奶奶恒右、韦柚恒左</strong>。全片素颜写实、绝不磨皮。</p>
    <div class="grid wide">
      {card_img_html("03_Assets_1_W/images/char_01_shendong_sheet.png", "沈东 · 25岁（男主 / 旁白者）", "细框圆角眼镜 · 浅灰衬衫 · 磨旧帆布包 · 磨损胶片相机")}
      {card_img_html("03_Assets_1_W/images/char_02_ayou_sheet.png", "韦柚/阿柚 · 24岁（女主 / 枫香染传承人）", "靛蓝立领布依衣 · 素银簪 · 梨涡 · 指缝淡蓝靛痕")}
      {card_img_html("03_Assets_2_W/images/char_03_grandma_sheet.png", "奶奶韦阿婆 · 75岁（大泪点配角）", "青布包头 · 深靛右衽衣 · 真实皱纹老年斑 · 变形指节厚茧", "HTTP 503 待补")}
    </div>
  </section>

  <section id="props">
    <h2>二、核心道具与终版枫香染新布纹样（共 12 件）</h2>
    <p class="desc">质感铁律：所有道具均须保留真实生活包浆与磨损，禁止崭新道具感；枫香染严禁混称苗族蜡染。</p>
    <div class="grid wide" style="margin-bottom:16px;">
      {card_img_html("03_Assets_2_W/images/prop_new_cloth_motif.png", "PROP_10 终版新枫香染布纹样", "蓝白青花瓷质感 · 有线风筝拴向寨子 · 紫亮侗家亮布镶边")}
      {card_img_html("03_Assets_1_W/images/props_sheet_core.png", "核心道具平铺质感设定板", "采访本 · 枫香油笔铜锅 · 相机 · 粗瓷茶杯 · 断线风筝布 · 旧布", "HTTP 503 待补")}
    </div>
    <table>
      <thead><tr><th style="width:90px">编号</th><th style="width:220px">道具名称</th><th style="width:240px">出现镜号</th><th>质感与连续性硬约束</th></tr></thead>
      <tbody>
        {''.join(f"<tr><td><code>{x['id']}</code></td><td><strong>{x['name']}</strong></td><td>{x['shots']}</td><td>{x['constraint']}</td></tr>" for x in PROPS)}
      </tbody>
    </table>
  </section>

  <section id="scenes">
    <h2>三、11 大实景电影概念情绪板（07_Video Reference_1_W）</h2>
    <p class="desc">时间跨度约两个半月（7月上旬青绿稻浪+青刺梨 → 9月下旬金黄稻浪+金黄熟刺梨）。已实绘 9 张核心场景帧，其余待内置生图配额（约 5h）重置后一键补齐。</p>
    <div class="grid">
      {''.join(card_img_html(rp, f"{code} · {t}", sub, b) for code, t, sub, rp, b in ref_cards)}
    </div>
  </section>

  <section id="blender">
    <h2>四、Blender 5.3.0 3D 空间白模与 180° 轴线机位图（05_3D Blender_1_W）</h2>
    <p class="desc">Windows 本机实建 3 套可编辑 <code>.blend</code> 白模，硬锁定染坊纵深、<strong>火塘偏左/吊壶嘴右倾30°/影子右倾</strong> 与梵净山金顶构图。</p>
    <div class="grid">
      {''.join(card_img_html(f"05_3D Blender_1_W/renders/{fn}", t, sub) for fn, t, sub in wb_cards)}
    </div>
  </section>

  <section id="lineart">
    <h2>五、4K (3840×2160) 精细结构线稿样本（08_Nano Reference_1_W）</h2>
    <p class="desc">复刻 ROAYER <code>04:55 8号 香蕉概念图（线稿·4K）</code>，供 Nano Banana / ControlNet / Seedance 精确控构图使用。</p>
    <div class="grid">
      {''.join(card_img_html(f"08_Nano Reference_1_W/lineart_4k/{p.name}", p.stem.replace("line4k_",""), "3840×2160 4K PNG 暖纸墨线") for p in line_files[:12])}
    </div>
  </section>

  <section id="color">
    <h2>六、柯达 Vision3 200T 色彩圣经与 3D LUT 实测对比（09_Color Grade_1_W）</h2>
    <p class="desc">已生成 7 套标准 33×33×33 Adobe <code>.cube</code> LUT，可直接导入 DaVinci Resolve / Premiere / Photoshop / FFmpeg。</p>
    <div class="palette" style="margin-bottom:16px;">
      <div class="swatch"><div class="col" style="background:#1c3b6b"></div><div class="info"><strong>布依枫香靛蓝</strong><br>#1C3B6B · 染布/阿柚主色</div></div>
      <div class="swatch"><div class="col" style="background:#d9c8ae"></div><div class="info"><strong>本白棉布/浅灰</strong><br>#D9C8AE · 沈东/留白基底</div></div>
      <div class="swatch"><div class="col" style="background:#d99b43"></div><div class="info"><strong>柯达晨昏暖金</strong><br>#D99B43 · 黄金时刻高光</div></div>
      <div class="swatch"><div class="col" style="background:#b84323"></div><div class="info"><strong>火塘炭火/丹霞红</strong><br>#B84323 · 2200K 低照度</div></div>
      <div class="swatch"><div class="col" style="background:#2d6e5e"></div><div class="info"><strong>小七孔翡翠/夏稻</strong><br>#2D6E5E · 盛夏物候</div></div>
      <div class="swatch"><div class="col" style="background:#3a2748"></div><div class="info"><strong>侗家紫亮布</strong><br>#3A2748 · SH_042/136 镶边</div></div>
    </div>
    <div class="grid wide">
      {''.join(card_img_html(f"09_Color Grade_1_W/comparisons/{p.name}", p.stem.replace("compare_",""), "左：原图 ｜ 右：对应场景 3D LUT + 胶片颗粒") for p in comp_files)}
    </div>
  </section>
</main>
<div id="lightbox" onclick="closeLightbox()">
  <span class="close">&times;</span>
  <img id="lbImg" src="" alt="">
  <p id="lbCap"></p>
</div>
<script>
  let z = 1;
  function setZoom(d) {{ z = Math.min(1.5, Math.max(0.6, +(z + d).toFixed(2))); applyZoom(); }}
  function resetZoom() {{ z = 1; applyZoom(); }}
  function applyZoom() {{
    document.getElementById('boardWrap').style.transform = `scale(${{z}})`;
    document.getElementById('zoomLabel').textContent = Math.round(z * 100) + '%';
  }}
  function openLightbox(src, cap) {{
    document.getElementById('lbImg').src = src;
    document.getElementById('lbCap').textContent = cap;
    document.getElementById('lightbox').classList.add('show');
  }}
  function closeLightbox() {{ document.getElementById('lightbox').classList.remove('show'); }}
  document.addEventListener('keydown', e => {{ if (e.key === 'Escape') closeLightbox(); }});
</script>
</body>
</html>
"""
(ROOT / "00_MIRO_1_W" / "miro_asset_board.html").write_text(miro_html, encoding="utf-8")

# ------------------------------------------------------------
# 2. 生成 Production_Canvas_W/production_canvas.html（真正生产工作台）
# ------------------------------------------------------------
prod_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Production_Canvas_W｜《贵州之恋》153镜三员工生产工作台</title>
<style>
  :root {{
    --bg: #131822; --panel: #1b2230; --panel2: #222b3c; --border: #313d54;
    --ink: #eef2f7; --muted: #a4b1c6; --accent: #e5b357; --indigo: #4c82d6;
    --ok: #38c172; --warn: #f6ad55; --danger: #f56565;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: "Microsoft YaHei", "PingFang SC", system-ui, sans-serif;
    background: var(--bg); color: var(--ink); height: 100vh; display: flex; flex-direction: column; overflow: hidden;
  }}
  header {{
    display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 18px;
    background: #0f141d; border-bottom: 1px solid var(--border); flex-shrink: 0;
  }}
  .brand {{ display: flex; align-items: center; gap: 10px; }}
  .badge {{ background: var(--accent); color: #12161f; font-weight: 700; font-size: 12px; padding: 3px 9px; border-radius: 999px; }}
  .stats {{ display: flex; gap: 14px; font-size: 12px; color: var(--muted); flex-wrap: wrap; }}
  .stats strong {{ color: var(--ink); font-size: 13px; }}
  .link-btn {{
    color: var(--ink); text-decoration: none; font-size: 12px; padding: 6px 12px;
    border-radius: 8px; border: 1px solid var(--border); background: var(--panel);
  }}
  .link-btn:hover {{ border-color: var(--accent); color: var(--accent); }}
  .layout {{ display: flex; flex: 1; min-height: 0; }}
  aside {{
    width: 310px; background: var(--panel); border-right: 1px solid var(--border);
    display: flex; flex-direction: column; flex-shrink: 0;
  }}
  .filters {{ padding: 10px; border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; }}
  .filters input, .filters select {{
    width: 100%; background: var(--bg); color: var(--ink); border: 1px solid var(--border);
    padding: 7px 10px; border-radius: 8px; font-size: 12px;
  }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 5px; }}
  .chip {{
    font-size: 11px; padding: 3px 8px; border-radius: 999px; border: 1px solid var(--border);
    background: var(--panel2); color: var(--muted); cursor: pointer;
  }}
  .chip.active {{ background: var(--indigo); color: #fff; border-color: var(--indigo); }}
  .shot-list {{ flex: 1; overflow-y: auto; padding: 6px; }}
  .s-item {{
    padding: 8px 10px; border-radius: 8px; margin-bottom: 4px; cursor: pointer;
    border: 1px solid transparent; background: rgba(255,255,255,0.02);
  }}
  .s-item:hover {{ background: var(--panel2); }}
  .s-item.active {{ background: #26344d; border-color: var(--accent); }}
  .s-item .top {{ display: flex; justify-content: space-between; align-items: center; font-size: 12px; font-weight: 600; }}
  .s-item .sub {{ font-size: 11px; color: var(--muted); margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .dot {{ display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 4px; }}
  .st-todo {{ background: #64748b; }} .st-img {{ background: #4c82d6; }} .st-done {{ background: #38c172; }} .st-fix {{ background: #f56565; }}
  main {{ flex: 1; overflow-y: auto; padding: 18px 22px; display: flex; flex-direction: column; gap: 16px; }}
  .curve-box {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 10px 14px;
  }}
  .head-card {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px;
    display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; align-items: flex-start;
  }}
  .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .tbadge {{ font-size: 11px; padding: 3px 8px; border-radius: 6px; background: var(--panel2); border: 1px solid var(--border); }}
  .tbadge.gold {{ color: var(--accent); border-color: #6b5324; }}
  .tbadge.red {{ color: #feb2b2; border-color: #742a2a; }}
  .tbadge.warn {{ color: #fbd38d; border-color: #7b4a12; background: #2c2012; }}
  .nodes {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 14px; }}
  .node {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px;
    display: flex; flex-direction: column; gap: 10px;
  }}
  .node h3 {{
    margin: 0; font-size: 14px; color: var(--accent); display: flex; justify-content: space-between; align-items: center;
  }}
  .node .emp {{ font-size: 11px; color: var(--muted); background: var(--panel2); padding: 2px 7px; border-radius: 999px; font-weight: 400; }}
  .preview {{ aspect-ratio: 16/9; background: #0d1118; border-radius: 8px; overflow: hidden; display: flex; align-items: center; justify-content: center; border: 1px solid var(--border); }}
  .preview img, .preview video {{ width: 100%; height: 100%; object-fit: cover; }}
  .preview .empty {{ color: #718096; font-size: 12px; text-align: center; padding: 12px; }}
  pre {{
    margin: 0; background: #0e131b; border: 1px solid var(--border); border-radius: 8px; padding: 10px;
    font-size: 12px; line-height: 1.55; white-space: pre-wrap; word-break: break-word; color: #dbe4f0;
    max-height: 220px; overflow-y: auto; font-family: "Microsoft YaHei", Consolas, monospace;
  }}
  .btn {{
    background: var(--panel2); color: var(--ink); border: 1px solid var(--border); padding: 6px 11px;
    border-radius: 7px; font-size: 12px; cursor: pointer; font-weight: 500;
  }}
  .btn:hover {{ border-color: var(--accent); color: var(--accent); }}
  .btn.gold {{ background: var(--accent); color: #12161f; border-color: var(--accent); font-weight: 700; }}
  .btn-row {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  #toast {{
    position: fixed; bottom: 22px; right: 24px; background: var(--ok); color: #0b1c12;
    font-weight: 700; padding: 9px 16px; border-radius: 8px; font-size: 13px; display: none; z-index: 999;
  }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <span class="badge">工作画布 · Production</span>
    <strong style="font-size:15px;">《贵州之恋》三员工短上下文生产工作台</strong>
    <span style="font-size:12px;color:var(--muted);">（一镜一新：05白模 → 06提示词 → 07概念图 → 08香蕉4K → 云端视频 → 09校色）</span>
  </div>
  <div class="stats">
    <span>镜头 <strong>153</strong></span>
    <span>总长 <strong>600s (10:00)</strong></span>
    <span>旁白 <strong>18</strong></span>
    <span>已通过 <strong id="doneCount">0</strong>/153</span>
    <a class="link-btn" href="../00_MIRO_1_W/miro_asset_board.html">← 返回 Miro 资产板</a>
  </div>
</header>
<div class="layout">
  <aside>
    <div class="filters">
      <input id="q" placeholder="搜索镜号 / 台词 / 画面关键词..." oninput="renderList()">
      <select id="sceneSel" onchange="renderList()">
        <option value="0">全部 11 个场景（153 镜）</option>
        {''.join(f'<option value="{sc["scene_id"]}">{sc["scene_code"]} · {sc["title"]} ({sc["actual_shot_count"]}镜 / {sc["actual_duration_sec"]}s)</option>' for sc in SHOTS_DATA["scenes"])}
      </select>
      <div class="chips" id="chips">
        <span class="chip active" data-f="all" onclick="setFilter(this)">全部</span>
        <span class="chip" data-f="ref" onclick="setFilter(this)">有概念图</span>
        <span class="chip" data-f="wb" onclick="setFilter(this)">有3D白模</span>
        <span class="chip" data-f="nar" onclick="setFilter(this)">🎙️旁白(18)</span>
        <span class="chip" data-f="tear" onclick="setFilter(this)">😢泪点(14)</span>
        <span class="chip" data-f="red" onclick="setFilter(this)">🚩红线(5)</span>
        <span class="chip" data-f="hook" onclick="setFilter(this)">🪝钩子(9)</span>
        <span class="chip" data-f="flag" onclick="setFilter(this)">⚠️待审计</span>
      </div>
    </div>
    <div class="shot-list" id="shotList"></div>
  </aside>
  <main>
    <div class="curve-box">
      <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--muted);margin-bottom:4px;">
        <span>全片情绪曲线 &amp; 五级泪点时间轴（点击任意节点直达该镜）</span>
        <span>🔴 SH_049大歌 · SH_057-59火塘 · SH_096-100梵净山 · SH_144旧布一滴泪</span>
      </div>
      <svg id="emoSvg" viewBox="0 0 1000 58" style="width:100%;height:58px;display:block;cursor:pointer;"></svg>
    </div>
    <div id="detail"></div>
  </main>
</div>
<div id="toast">已复制到剪贴板</div>
<script>
const SHOTS = {json.dumps(ui_shots, ensure_ascii=False)};
let curFilter = 'all';
let curId = 1;
const STORE_KEY = 'guizhou_love_shot_status_v1';
let statusMap = JSON.parse(localStorage.getItem(STORE_KEY) || '{{}}');

// 默认初始化已有概念图状态
SHOTS.forEach(s => {{
  if (!statusMap[s.id]) {{
    if (s.clip) statusMap[s.id] = 'done';
    else if (s.id === 129 || s.id === 46) statusMap[s.id] = 'fix';
    else if (s.ref) statusMap[s.id] = 'img';
    else statusMap[s.id] = 'todo';
  }}
}});

function saveStatus(id, val) {{
  statusMap[id] = val;
  localStorage.setItem(STORE_KEY, JSON.stringify(statusMap));
  updateDoneCount();
  renderList();
}}
function updateDoneCount() {{
  document.getElementById('doneCount').textContent = Object.values(statusMap).filter(v => v === 'done').length;
}}
function setFilter(el) {{
  document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
  el.classList.add('active');
  curFilter = el.dataset.f;
  renderList();
}}
function matchFilter(s) {{
  const sc = +document.getElementById('sceneSel').value;
  if (sc && s.sc !== sc) return false;
  if (curFilter === 'ref' && !s.ref) return false;
  if (curFilter === 'wb' && !s.wb) return false;
  if (curFilter === 'nar' && !s.nar) return false;
  if (curFilter === 'tear' && !s.tear) return false;
  if (curFilter === 'red' && !s.red) return false;
  if (curFilter === 'hook' && !s.hook) return false;
  if (curFilter === 'flag' && (!s.flags || !s.flags.length)) return false;
  const q = document.getElementById('q').value.trim().toLowerCase();
  if (q) {{
    const blob = `${{s.code}} ${{s.sc_title}} ${{s.vis}} ${{s.dlg}} ${{s.nar}} ${{s.size}}`.toLowerCase();
    if (!blob.includes(q)) return false;
  }}
  return true;
}}
function renderList() {{
  const box = document.getElementById('shotList');
  const filtered = SHOTS.filter(matchFilter);
  box.innerHTML = filtered.map(s => {{
    const st = statusMap[s.id] || 'todo';
    const marks = (s.ref?'🖼️':'') + (s.wb?'🧊':'') + (s.nar?'🎙️':'') + (s.cry3?'💧':(s.tear?'😢':'')) + (s.red?'🚩':'') + (s.flags.length?'⚠️':'');
    return `<div class="s-item ${{s.id===curId?'active':''}}" onclick="selectShot(${{s.id}})">
      <div class="top"><span><i class="dot st-${{st}}"></i>${{s.code}} · ${{s.size}}</span><span style="color:var(--muted);font-weight:400;">${{s.tc}} (${{s.dur}}s)</span></div>
      <div class="sub">${{marks}} ${{s.vis || s.dlg || s.sc_title}}</div>
    </div>`;
  }}).join('') || '<div style="padding:18px;color:var(--muted);font-size:12px;">没有匹配的镜头</div>';
}}
function drawCurve() {{
  const svg = document.getElementById('emoSvg');
  const pts = SHOTS.map(s => `${{((s.start + s.dur/2)/600*1000).toFixed(1)}},${{(54 - s.emo*0.48).toFixed(1)}}`).join(' ');
  const peaks = [49, 58, 96, 100, 144].map(id => {{
    const s = SHOTS[id-1];
    const x = ((s.start + s.dur/2)/600*1000).toFixed(1);
    const y = (54 - s.emo*0.48).toFixed(1);
    return `<circle cx="${{x}}" cy="${{y}}" r="4" fill="#f56565" onclick="selectShot(${{id}})"><title>${{s.code}} 泪点峰值</title></circle>`;
  }}).join('');
  const cur = SHOTS[curId-1];
  const cx = ((cur.start + cur.dur/2)/600*1000).toFixed(1);
  svg.innerHTML = `
    <polyline points="0,54 ${{pts}} 1000,54" fill="rgba(229,179,87,0.12)" stroke="none"/>
    <polyline points="${{pts}}" fill="none" stroke="#e5b357" stroke-width="2"/>
    <line x1="${{cx}}" y1="0" x2="${{cx}}" y2="58" stroke="#4c82d6" stroke-width="2" stroke-dasharray="3,2"/>
    ${{peaks}}
  `;
  svg.onclick = (e) => {{
    const rect = svg.getBoundingClientRect();
    const sec = ((e.clientX - rect.left) / rect.width) * 600;
    const hit = SHOTS.find(s => sec >= s.start && sec < s.start + s.dur) || SHOTS[0];
    selectShot(hit.id);
  }};
}}
function copyText(txt, label) {{
  navigator.clipboard.writeText(txt).then(() => {{
    const t = document.getElementById('toast');
    t.textContent = '✓ 已复制：' + label;
    t.style.display = 'block';
    setTimeout(() => t.style.display = 'none', 1800);
  }});
}}
function selectShot(id) {{
  curId = id;
  const s = SHOTS[id-1];
  const st = statusMap[id] || 'todo';
  const tags = [
    `<span class="tbadge">${{s.sc_code}} · ${{s.sc_title}}</span>`,
    `<span class="tbadge gold">${{s.tc}} ｜ ${{s.dur}}秒</span>`,
    `<span class="tbadge">${{s.size}} ｜ ${{s.move}} ｜ ${{s.angle}}</span>`,
    s.nar ? `<span class="tbadge gold">🎙️ 旁白：${{s.nar_lvl}}</span>` : '',
    s.cry3 ? `<span class="tbadge red">💧 全片唯一三级哭泣（单滴泪 · 1.5s静默）</span>` : (s.tear ? `<span class="tbadge red">😢 泪点专项镜</span>` : ''),
    s.red ? `<span class="tbadge red">🚩 红色暗线（口述闲谈）</span>` : '',
    s.fire ? `<span class="tbadge warn">🔥 火塘锚点：偏左 / 壶嘴右倾30° / 影子右倾</span>` : '',
    s.hook ? `<span class="tbadge gold">🪝 启程转场钩子</span>` : '',
    s.slow ? `<span class="tbadge">⏱️ 60fps 升格</span>` : '',
    s.hand ? `<span class="tbadge">✋ 五指保护</span>` : '',
  ].filter(Boolean).join('');

  const flagHtml = s.flags.length
    ? `<div style="margin-top:8px;padding:8px 10px;border-radius:8px;background:#2f2012;border:1px solid #8a5614;color:#fbd38d;font-size:12px;">⚠️ <strong>审计提醒：</strong>${{s.flags.join('；')}}</div>`
    : '';

  const cmdSeedance = `python "06_Seedance Prompt_1_W\\\\cloud_video_runner.py" --provider seedance --shots ${{s.id}} --max-budget-cny 10`;

  document.getElementById('detail').innerHTML = `
    <div class="head-card">
      <div style="flex:1;min-width:260px;">
        <div style="display:flex;align-items:center;gap:10px;">
          <h2 style="margin:0;font-size:20px;">${{s.code}}</h2>
          <button class="btn" onclick="selectShot(Math.max(1,${{s.id-1}}))">← 上一镜</button>
          <button class="btn" onclick="selectShot(Math.min(153,${{s.id+1}}))">下一镜 →</button>
        </div>
        <div class="tags">${{tags}}</div>
        <div style="margin-top:10px;font-size:13px;line-height:1.65;color:#dbe4f0;">
          <div><strong>站位朝向：</strong>${{s.block || '—'}}</div>
          <div><strong>画面内容：</strong>${{s.vis || '⚠️ 原稿缺失（见06提示词补全建议）'}}</div>
          ${{s.dlg ? `<div><strong>台词/声音：</strong>${{s.dlg}}</div>` : ''}}
          ${{s.nar ? `<div style="color:var(--accent);"><strong>沈东旁白：</strong>“${{s.nar}}”</div>` : ''}}
          ${{s.date ? `<div><strong>日期字幕：</strong><code>${{s.date}}</code></div>` : ''}}
          ${{s.poem ? `<div><strong>诗句字幕：</strong><code>${{s.poem}}</code></div>` : ''}}
        </div>
        ${{flagHtml}}
      </div>
      <div style="display:flex;flex-direction:column;gap:8px;min-width:165px;">
        <label style="font-size:11px;color:var(--muted);">当前镜头状态（本地保存）</label>
        <select onchange="saveStatus(${{s.id}}, this.value)" style="background:var(--bg);color:var(--ink);border:1px solid var(--border);padding:7px;border-radius:8px;">
          <option value="todo" ${{st==='todo'?'selected':''}}>⚪ 待生图/待生成</option>
          <option value="img" ${{st==='img'?'selected':''}}>🔵 首帧参考已就绪</option>
          <option value="fix" ${{st==='fix'?'selected':''}}>🔴 需修订/重绘</option>
          <option value="done" ${{st==='done'?'selected':''}}>🟢 视频已验收通过</option>
        </select>
        <button class="btn gold" onclick="copyText(SHOTS[${{s.id-1}}].p_cloud, '${{s.code}} 精简导演版Prompt')">一键复制 06 提示词</button>
        <button class="btn" onclick="copyText('${{cmdSeedance}}', '单镜 Seedance CLI 命令')">复制单镜生成命令</button>
      </div>
    </div>

    <div class="nodes">
      <div class="node">
        <h3>05 · 3D 场景白模 <span class="emp">Blender 5.3 (_W)</span></h3>
        <div class="preview">${{s.wb ? `<img src="${{s.wb}}" alt="3D白模">` : '<div class="empty">本镜无独立白模<br>沿用同场景光影与180°轴线</div>'}}</div>
        <div style="font-size:12px;color:var(--muted);">独立短上下文包：<code>06_Seedance Prompt_1_W/per_shot_packs/${{s.code}}.txt</code></div>
      </div>

      <div class="node">
        <h3>07 · 首帧概念图 <span class="emp">员工 07 · 调机位</span></h3>
        <div class="preview">${{s.ref ? `<img src="${{s.ref}}" alt="概念图">` : '<div class="empty">尚未单镜实绘<br>（内置配额重置后可免费补齐或走API）</div>'}}</div>
        <div style="font-size:12px;color:var(--muted);">${{s.id===129?'⚠️ 质检：左侧多1名男性，建议重绘':(s.ref?'✓ 已自动挂载为云端 I2V 首帧':'待补充首帧概念参考')}}</div>
      </div>

      <div class="node">
        <h3>08 · 香蕉 4K 线稿 <span class="emp">员工 08 · 3840×2160</span></h3>
        <div class="preview">${{s.line ? `<img src="${{s.line}}" alt="4K线稿">` : '<div class="empty">生成 07 概念图后运行<br><code>generate_lineart_4k.py</code> 自动提取</div>'}}</div>
        <button class="btn" onclick="copyText(SHOTS[${{s.id-1}}].p_nano, '${{s.code}} Nano 4K 提示词')">复制 Nano Banana 4K 提示词</button>
      </div>

      <div class="node">
        <h3>06→云端 · Seedance 实拍视频 <span class="emp">24fps · 含原生音</span></h3>
        <div class="preview">${{s.clip ? `<video src="${{s.clip}}" controls loop playsinline preload="metadata"></video>` : '<div class="empty">尚未生成云端视频<br><code>Seedance_Clips/shot_' + String(s.id).padStart(3,'0') + '.mp4</code></div>'}}</div>
        <div style="font-size:12px;color:${{s.clip?'var(--ok)':'var(--muted)'}};">${{s.clip ? '✓ 实拍级 AI 动态镜头已入库（可直接播放）' : '点击上方按钮复制单镜生成命令'}}</div>
      </div>

      <div class="node">
        <h3>09 · 校色 LUT 预览 <span class="emp">员工 09 · Kodak 200T</span></h3>
        <div class="preview">${{s.comp ? `<img src="${{s.comp}}" alt="LUT对比">` : '<div class="empty">待输入图像/视频后自动应用<br><code>' + s.lut + '</code></div>'}}</div>
        <div style="font-size:12px;color:var(--muted);">绑定 LUT：<code>09_Color Grade_1_W/luts/${{s.lut}}</code></div>
      </div>

      <div class="node" style="grid-column: span 2;">
        <h3>06 · 视频提示词（一镜一新短上下文） <span class="emp">员工 06 · Seedance / MiniMax</span></h3>
        <div class="btn-row">
          <button class="btn gold" onclick="copyText(SHOTS[${{s.id-1}}].p_cloud, '精简导演版Prompt')">复制精简导演版</button>
          <button class="btn" onclick="copyText(SHOTS[${{s.id-1}}].p_neg, '负面提示词V2')">复制负面词 V2</button>
          <button class="btn" onclick="copyText(SHOTS[${{s.id-1}}].p_full, '完整V2.0拼接版')">复制完整 V2.0 版</button>
        </div>
        <pre>${{s.p_cloud.replace(/</g,'&lt;')}}</pre>
        <details>
          <summary style="font-size:12px;color:var(--muted);cursor:pointer;">展开完整 V2.0 工业化拼接版（含全部六项硬约束）</summary>
          <pre style="margin-top:8px;">${{s.p_full.replace(/</g,'&lt;')}}</pre>
        </details>
      </div>
    </div>
  `;
  drawCurve();
  renderList();
}}

updateDoneCount();
selectShot(1);
</script>
</body>
</html>
"""
(ROOT / "Production_Canvas_W" / "production_canvas.html").write_text(prod_html, encoding="utf-8")
print("DONE: miro_asset_board.html and production_canvas.html generated!")
