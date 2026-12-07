# -*- coding: utf-8 -*-
"""
06_Seedance Prompt_1_W — 全片 153 镜 V2.0 一键提示词拼接器
严格按剧本第三部分“一键生成通用提示词 V2.0”规则组装：
  1) 完整工业化拼接版（full_v2_prompt）
  2) Seedance 2.0 / MiniMax Hailuo 精简导演版（cloud_api_prompt，≤900字避免模型截断）
  3) Nano Banana 4K 首帧/线稿参考版（nano_4k_prompt）
  4) 为每个镜头生成独立“一镜一新”短上下文包（per_shot_packs/SH_XXX.txt）
  5) 按 11 个场景拆分的 Markdown 手册（by_scene/SXX_*.md）
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "00_Project Base_1_W" / "07_分镜表" / "shots_153.json").read_text(encoding="utf-8"))
OUT = ROOT / "06_Seedance Prompt_1_W"
NANO_OUT = ROOT / "08_Nano Reference_1_W"
(OUT / "by_scene").mkdir(parents=True, exist_ok=True)
(OUT / "per_shot_packs").mkdir(parents=True, exist_ok=True)

MASTER_STYLE = (
    "电影写实风格，4K分辨率，24帧每秒，柯达Vision3 200T胶片质感，保留适度胶片颗粒度与空气透视层次，"
    "远山自然雾感，近景细节纹理；色彩真实自然，以自然光为基底，黄金时刻光线为主，晨雾、炊烟、水雾、"
    "云海具备真实体积感与动态；东方美学构图（三分法、留白、框架构图、负空间呼吸感）；人物表演生活化、"
    "克制化，情绪藏在微表情与小动作里；点光源场景保留暗部层次与真实色温衰减；写实基底上做诗意升华，"
    "绝不玄幻夸张，拒绝塑料感与影楼式打光。"
)

SIX_HARD_CONSTRAINTS = (
    "【六项硬约束】①真实生命状态：皮肤保留真实毛孔肌理、自然血色与肤色不均，绝不磨皮；呼吸起伏与口型肌肉自然联动；"
    "劳作细汗、爬山微喘发丝微乱、淋水发梢挂珠衣物洇湿；老年角色保留真实皱纹、老年斑、指节变形与厚茧。"
    "②注意力与情绪逻辑：视线严格聚焦交互对象，眼神有神，自然眨眼与微表情过渡，心动克制（闪躲/偷瞄/耳尖微红）。"
    "③物理动作：脚步扎实着地重心转移自然，手部抓握接触有重量感与指节形变，衣物/长发/裙摆/染布具延迟二次运动。"
    "④连续稳定环境：人物五官身高与服装识别元素全程统一，同场景光线方向阴影连贯，道具带真实生活包浆与磨损，物候严禁季节穿帮。"
)

LANDSCAPE_RULE = (
    "【风景美学】严格还原贵州实景地貌（喀斯特峰丛/干栏木楼/榫卯鼓楼/苗寨吊脚楼/波浪公路/红云金顶/丹霞赤壁/瀑布水雾/翡翠溪流），"
    "大景小人物、构图留白、含人物锚点禁止纯空镜堆砌，航拍/移动速度≤3°/秒。"
)

EMOTION_RULE = (
    "【情绪表演硬约束】哭泣严格三级分级：一级眼眶微红、二级含泪不落、三级泪落无声（全片仅镜头144一处且仅一滴泪，"
    "无擦拭无抽泣无声，肩轻颤一次）。严禁嚎啕大哭、抱头痛哭、双眼同落泪、偶像剧式夸张表演。"
)

CHAR_SHENDONG = (
    "沈东（男主，25岁，恒居画面左侧）：清隽斯文中国青年男性，干净短发，细框圆角眼镜，浅灰或米白简约衬衫（旅途可加轻薄外套，梵净山着登山装，回村复原），磨旧帆布包，复古胶片相机；腼腆认真。"
)
CHAR_AYOU = (
    "韦柚/阿柚（女主，24岁，双人同框恒居画面右侧、祖孙同框居左）：贵州布依族姑娘，眉眼清澈笑有梨涡，黑发挽髻插素银簪（禁堆砌苗族盛装银饰），指缝淡蓝靛痕；靛蓝立领布依上衣、刺绣袖口、百褶长裙、沾蓝靛印帆布围裙（登山/雨天用靛蓝轻便装）。"
)
CHAR_GRANDMA = (
    "奶奶韦阿婆（75岁，祖孙同框恒居画面右侧）：布依族老手艺人，青布包头，深靛右衽衣，真实皱纹老年斑，手背深蓝靛痕、指节变形有厚茧。"
)
DUO_AXIS = "【180°轴线】双人同框沈东恒左、阿柚恒右，身高差约半头；祖孙同框奶奶恒右、阿柚恒左，视线前后连贯严禁越轴。"

FIREPIT_ANCHOR = (
    "【火塘固定空间锚点】火塘位于两人正中偏左；吊壶壶嘴明确朝右30°；暖红光源高度齐膝、衰减半径约1米；板壁影子右倾；过肩交替调度，动态火花单独成镜。"
)
HAND_PROTECT = "【手部保护】独立手部特写，五指完整、指节比例自然、真实指纹与接触形变，无多指少指、无融合穿模。"

TEAR_EXTRA = (
    "【泪点专项】身体信号先于面部（手指收紧/呼吸变浅/别开视线半秒）；严禁煽情配乐切入；镜头143台词后与144全镜各留足1.5秒纯虫鸣静默。"
)
REDLINE_EXTRA = (
    "【红色暗线语气】点到即止、口述家常闲谈、不展开不说教不升华；无纪念馆式停留、无史料展柜/闪回、无具体历史人物与战争场面。"
)

NEGATIVE_V2 = (
    "过度磨皮，塑料陶瓷皮肤，面部畸变，五官漂移，换脸换装，发型漂移，手指异常（多指/少指/融合/穿模），"
    "肢体扭曲，漂浮滑步，机械平移，光影方向矛盾，越轴换边，画面文字乱码，水印logo，过度滤镜，超现实特效，"
    "崭新道具感，嚎啕大哭，抱头痛哭，双眼同落泪，哭腔配音，偶像剧夸张表演，说教感，面对镜头说话，"
    "老年角色年轻化磨皮，民族服饰形制错误（布依堆砌苗银/混穿），季节物候穿帮，火塘光源漂移。"
)

# 概念图/3D白模自动挂载映射
CONCEPT_REF_MAP = {
    1: "07_Video Reference_1_W/images/ref_SH_001_haohuohong_dawn.png",
    2: "07_Video Reference_1_W/images/ref_SH_002_indigo_cloth_wave.png",
    12: "07_Video Reference_1_W/images/ref_SH_012_bookstore_meet.png",
    40: "07_Video Reference_1_W/images/ref_SH_040_zhaoxing_mist.png",
    46: "07_Video Reference_1_W/images/ref_SH_046_dong_grand_song.png",
    53: "07_Video Reference_1_W/images/ref_SH_053_firepit_talk.png",
    74: "07_Video Reference_1_W/images/ref_SH_074_xijiang_lights.png",
    82: "07_Video Reference_1_W/images/ref_SH_082_torch_festival.png",
    94: "07_Video Reference_1_W/images/ref_SH_094_fanjing_cloudsea.png",
    100: "07_Video Reference_1_W/images/ref_SH_100_fanjing_hands_back.png",
    102: "07_Video Reference_1_W/images/ref_SH_102_chishui_danxia.png",
    110: "07_Video Reference_1_W/images/ref_SH_110_huangguoshu_rainbow.png",
    116: "07_Video Reference_1_W/images/ref_SH_116_xiaoqikong_emerald.png",
    122: "07_Video Reference_1_W/images/ref_SH_122_wanfenglin_autumn.png",
    129: "07_Video Reference_1_W/images/ref_SH_129_qingyan_alley.png",
    144: "07_Video Reference_1_W/images/ref_SH_144_old_cloth_tear.png",
    151: "07_Video Reference_1_W/images/ref_SH_151_finale_haohuohong_autumn.png",
}
WHITEBOX_REF_MAP = {
    2: "05_3D Blender_1_W/renders/wb_S01_SH002_cloth_wave.png",
    14: "05_3D Blender_1_W/renders/wb_S01_SH014_workshop_interior.png",
    53: "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png",
    54: "05_3D Blender_1_W/renders/wb_S02_SH054_ots_ayou.png",
    55: "05_3D Blender_1_W/renders/wb_S02_SH055_ots_shendong.png",
    56: "05_3D Blender_1_W/renders/wb_S02_SH054_ots_ayou.png",
    59: "05_3D Blender_1_W/renders/wb_S02_SH055_ots_shendong.png",
    60: "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png",
    62: "05_3D Blender_1_W/renders/wb_S02_SH053_firepit_master.png",
    94: "05_3D Blender_1_W/renders/wb_S05_SH094_summit_wide.png",
    100: "05_3D Blender_1_W/renders/wb_S05_SH100_cloudsea_back.png",
}

scene_map = {sc["scene_id"]: sc for sc in DATA["scenes"]}
records = []
nano_md = [
    "# 08_Nano Reference_1_W — 全片 153 镜 Nano Banana / 4K 首帧与线稿提示词库",
    "",
    "> 用途：复刻 ROAYER `04:55 8号 香蕉概念图（线稿·4K）`，当 `06` 提示词需要精确构图或 `07` 机位调整后，使用下方纯静态 4K 首帧描述驱动 Nano Banana / 商业生图模型生成 3840×2160 高清参考图与线稿。",
    "",
]

for s in DATA["shots"]:
    sid = s["shot_id"]
    sc = scene_map[s["scene_id"]]
    chars = s["characters_detected"]
    visual_txt = s["visual"]
    visual_note = ""
    if not visual_txt and sid == 131:
        visual_txt = "【待审核补全】午后青岩古镇背街石碑旁，两人并肩停立。阿柚（右）微侧头以日常聊家常的平静神态轻声开口，沈东（左）从“一九三五”石碑收回视线望向她，巷中行人远景虚化缓行。"
        visual_note = "（注：原稿SH_131缺画面内容行，已据站位与上下文补全）"

    dialogue_txt = s["dialogue"]
    if sid in (149, 150) and "敬祖先，尝新米" in dialogue_txt:
        if sid == 149:
            dialogue_txt += " 【⚠️审计提醒：疑为误粘贴SH_147台词，建议确认替换为沈东承诺与“这回，有线”回梗】"
        else:
            dialogue_txt += " 【⚠️审计提醒：疑为误粘贴SH_147台词，建议确认改为无台词混剪】"

    # 人物块
    char_blocks = []
    if "沈东" in chars:
        char_blocks.append(CHAR_SHENDONG)
    if "韦柚" in chars:
        char_blocks.append(CHAR_AYOU)
    if "奶奶" in chars:
        char_blocks.append(CHAR_GRANDMA)
    if len(char_blocks) >= 2:
        char_blocks.append(DUO_AXIS)
    char_str = " ".join(char_blocks) if char_blocks else "【群像/景物镜】人物均以自然生活化群像呈现，无主角漂移风险。"

    # 1) Full V2 prompt
    parts = [
        f"【统一风格指令V2】{MASTER_STYLE}",
        f"【场景光影】{sc['title']}｜{sc['lighting']}",
        SIX_HARD_CONSTRAINTS,
    ]
    if s["is_landscape"]:
        parts.append(LANDSCAPE_RULE)
    if s["is_tear_shot"] or s["is_crying_level3"]:
        parts.append(EMOTION_RULE)
    parts.append(f"【人物一致性V2】{char_str}")
    if s["is_firepit_anchor"]:
        parts.append(FIREPIT_ANCHOR)
    elif s["is_dialogue_ots"]:
        parts.append("【对话调度】过肩交替调度，视线连贯，严禁连续三镜双人同框，动态元素不与表演冲突。")
    if s["is_hand_closeup"]:
        parts.append(HAND_PROTECT)
    if s["has_narration"]:
        parts.append(f"【旁白情感V2·{s['narration_level']}】沈东25岁温和书卷气画外音（{s['narration_note']}），环境声先起0.5秒，与台词不重叠。旁白全文：「{s['narration_text']}」")
    if s["is_tear_shot"]:
        parts.append(TEAR_EXTRA)
    if s["is_crying_level3"]:
        parts.append("【三级哭泣特例】仅一滴泪沿脸颊落下砸在旧布蓝白纹样上洇开深色，无擦拭无抽泣无声，肩轻颤一次。")
    if s["is_red_line"]:
        parts.append(REDLINE_EXTRA)
    parts.append(f"【镜头语言】景别：{s['shot_size']}｜运镜：{s['camera_move']}｜角度：{s['angle']}｜时长：{s['duration_sec']}秒｜{'60fps升格慢镜' if s['is_slowmo'] else '24fps'}")
    parts.append(f"【站位朝向】{s['blocking']}")
    parts.append(f"【画面内容】{visual_txt}{visual_note}")
    if dialogue_txt:
        parts.append(f"【台词与声音】{dialogue_txt}")
    if s["date_subtitle"]:
        parts.append(f"【后期叠字·请勿AI生字】日期字幕：{s['date_subtitle']}")
    if s["poem_subtitle"]:
        parts.append(f"【后期叠字·请勿AI生字】诗句字幕：{s['poem_subtitle']}")
    parts.append(f"【负面提示V2】{NEGATIVE_V2}")
    full_v2 = "\n".join(parts)

    # 2) Cloud API 精简导演版（剥离原稿“字幕：...”避免 AI 在画面内自行生字/写错字，统一留给后期烧录）
    visual_no_sub = re.sub(r'字幕(?:浮现)?[：:]\s*[“"][^”"]+[”"][。．.]?', '', visual_txt)
    visual_no_sub = re.sub(r'画面下方浮现一行小字[：:]\s*[“"][^”"]+[”"][。．.]?', '', visual_no_sub).strip()
    season_tag = "7月上旬盛夏青绿稻浪与青色刺梨果" if s["scene_id"] == 1 else (
        "9月下旬秋分金黄稻浪与熟透金黄刺梨果" if s["scene_id"] == 11 else (
            "9月中旬秋意初起渐黄稻田" if s["scene_id"] in (9, 10) else "夏秋实景自然物候"
        )
    )
    compact_bits = [
        f"电影写实35mm胶片剧照动态化，柯达Vision3 200T质感，自然光与适度胶片颗粒，{season_tag}，纯画面零字幕零文字零水印。",
        f"镜头：{s['shot_size']}，{s['angle']}，{s['camera_move']}，{s['duration_sec']}秒。",
        f"地点与光影：{sc['title']}；{sc['lighting']}。",
        f"站位：{s['blocking']}",
        f"画面：{visual_no_sub}",
    ]
    if "沈东" in chars and "韦柚" in chars:
        compact_bits.append("人物锁定：左侧沈东(25岁细框眼镜浅灰衬衫磨旧帆布包)，右侧阿柚(24岁靛蓝布依立领衣素银簪梨涡指缝淡蓝靛痕)，180度轴线严禁换边。")
    elif "奶奶" in chars and "韦柚" in chars:
        compact_bits.append("人物锁定：右侧奶奶(75岁青布包头深靛右衽衣真实皱纹老年斑变形指节)，左侧阿柚(24岁靛蓝布依衣素银簪指缝淡蓝靛痕)。")
    elif "沈东" in chars:
        compact_bits.append("人物锁定：沈东(25岁细框眼镜短发浅灰衬衫磨旧帆布包，真实毛孔不磨皮)。")
    elif "韦柚" in chars:
        compact_bits.append("人物锁定：阿柚(24岁贵州布依族姑娘靛蓝立领衣刺绣袖口素银簪梨涡指缝淡蓝靛痕，不磨皮)。")
    if s["is_firepit_anchor"]:
        compact_bits.append("空间锚点：火塘居中偏左，吊壶壶嘴朝右30度，齐膝暖红炭火光衰减1米，板壁影子右倾。")
    if s["is_hand_closeup"]:
        compact_bits.append("手部保护：五指完整自然无畸变穿模。")
    if s["is_crying_level3"]:
        compact_bits.append("克制表演：仅单滴泪落旧布洇开深蓝水痕，无抽泣无声。")
    cloud_prompt = " ".join(compact_bits)

    # 3) Nano Banana 4K 静态首帧/线稿参考提示词
    nano_prompt = (
        f"[4K Still Keyframe · 16:9 · Kodak Vision3 200T · No Text] "
        f"{sc['title']}，{s['shot_size']}，{s['angle']}。{s['blocking']} {visual_txt} "
        f"光线：{sc['lighting']}。真实皮肤毛孔肌理、棉布经纬磨损质感、东方留白构图。"
        f"{' 严格锁定火塘偏左、吊壶嘴右倾30°、影子右倾。' if s['is_firepit_anchor'] else ''}"
    )

    ref_img = CONCEPT_REF_MAP.get(sid, "")
    wb_img = WHITEBOX_REF_MAP.get(sid, "")

    rec = {
        "shot_id": sid,
        "shot_code": s["shot_code"],
        "scene_id": s["scene_id"],
        "scene_code": s["scene_code"],
        "scene_title": s["scene_title"],
        "timecode": s["timecode"],
        "duration_sec": s["duration_sec"],
        "shot_size": s["shot_size"],
        "camera_move": s["camera_move"],
        "angle": s["angle"],
        "has_narration": s["has_narration"],
        "narration_text": s["narration_text"],
        "is_tear_shot": s["is_tear_shot"],
        "is_red_line": s["is_red_line"],
        "is_hook_shot": s["is_hook_shot"],
        "is_firepit_anchor": s["is_firepit_anchor"],
        "concept_ref_image": ref_img,
        "blender_whitebox_image": wb_img,
        "recommended_lut": s["recommended_lut"],
        "cloud_api_prompt": cloud_prompt,
        "negative_prompt": NEGATIVE_V2,
        "nano_4k_prompt": nano_prompt,
        "full_v2_prompt": full_v2,
        "audit_flags": s["audit_flags"],
    }
    records.append(rec)

    # 写独立“一镜一新”短上下文包（复刻 05:49 缩短上下文铁律）
    pack_txt = [
        f"=== 一镜一新 · 独立短上下文工作包：{s['shot_code']} ===",
        f"所属场景：{s['scene_code']} {s['scene_title']} ｜ 时间码：{s['timecode']} ｜ 时长：{s['duration_sec']}s",
        f"角色卡参考：03_Assets_1_W/images/char_01_shendong_sheet.png | char_02_ayou_sheet.png" + (" | 03_Assets_2_W/images/char_03_grandma_sheet.png" if "奶奶" in chars else ""),
        f"首帧概念图：{ref_img or '（尚未单镜实绘，可调用员工07生成）'}",
        f"3D 白模参考：{wb_img or '（无专用白模，沿用同场景光影）'}",
        f"推荐校色 LUT：09_Color Grade_1_W/luts/{s['recommended_lut']}",
        f"审计提醒：{'；'.join(s['audit_flags']) if s['audit_flags'] else '无'}",
        "",
        "--- [员工06 · Seedance / MiniMax 精简导演版提示词（推荐直接用于云端 API）] ---",
        cloud_prompt,
        "",
        "--- [员工06 · 负面提示词] ---",
        NEGATIVE_V2,
        "",
        "--- [员工08 · Nano Banana 4K 首帧/线稿提示词] ---",
        nano_prompt,
        "",
        "--- [完整 V2.0 工业化拼接版（归档与深度精修用）] ---",
        full_v2,
        "",
    ]
    (OUT / "per_shot_packs" / f"{s['shot_code']}.txt").write_text("\n".join(pack_txt), encoding="utf-8")

    nano_md.append(f"### {s['shot_code']}（{s['scene_code']}｜{s['timecode']}｜{s['shot_size']}）")
    if wb_img:
        nano_md.append(f"- **3D 白模底图**：`{wb_img}`")
    if ref_img:
        nano_md.append(f"- **已生成概念图**：`{ref_img}`")
    nano_md.append(f"- **Nano 4K Prompt**：\n```text\n{nano_prompt}\n```\n")

# 写总库 JSON & CSV
(OUT / "all_153_prompts.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
csv_cols = [
    "shot_id", "shot_code", "scene_code", "timecode", "duration_sec", "shot_size",
    "camera_move", "concept_ref_image", "blender_whitebox_image", "recommended_lut",
    "cloud_api_prompt", "negative_prompt", "nano_4k_prompt", "narration_text"
]
with open(OUT / "all_153_prompts.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=csv_cols)
    w.writeheader()
    for r in records:
        w.writerow({k: r[k] for k in csv_cols})

# 按 11 场景拆分手册
for sc in DATA["scenes"]:
    sid_sc = sc["scene_id"]
    sc_recs = [r for r in records if r["scene_id"] == sid_sc]
    safe_name = sc["title"].split("（")[0]
    lines = [
        f"# {sc['scene_code']} · {sc['title']} — 视频提示词手册（{len(sc_recs)} 镜 / {sc['actual_duration_sec']}s）",
        "",
        f"- **光影说明**：{sc['lighting']}",
        f"- **推荐 LUT**：`09_Color Grade_1_W/luts/{sc['recommended_lut']}`",
        "",
    ]
    for r in sc_recs:
        lines += [
            f"## {r['shot_code']}（{r['timecode']}｜{r['duration_sec']}s｜{r['shot_size']}｜{r['camera_move']}）",
            f"- 概念图：`{r['concept_ref_image'] or '待补齐'}` ｜ 白模：`{r['blender_whitebox_image'] or '—'}`",
            "**Seedance / MiniMax 精简导演版（一键复制）：**",
            "```text",
            r["cloud_api_prompt"],
            "```",
            "<details><summary>展开完整 V2.0 工业化拼接版</summary>",
            "",
            "```text",
            r["full_v2_prompt"],
            "```",
            "</details>",
            "",
        ]
    (OUT / "by_scene" / f"{sc['scene_code']}_{safe_name}.md").write_text("\n".join(lines), encoding="utf-8")

(NANO_OUT / "nano_banana_prompts_153.md").write_text("\n".join(nano_md), encoding="utf-8")
print(f"GENERATED {len(records)} shot prompts, 153 per_shot_packs, 11 scene manuals, and nano_banana_prompts_153.md!")
