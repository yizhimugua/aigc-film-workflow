# -*- coding: utf-8 -*-
"""
06_Seedance Prompt_1_W/ep01_story_runner.py
《贵州之恋 · 第一章：好花红初遇》连贯微电影（~86秒）Seedance 2.5 Flash 生成调度器
特性：
  - 使用 r2v (role: reference_image) 挂载无黑框单人高清定妆肖像，全程硬锁沈东/阿柚外貌与服装
  - 全部 prompt 彻底剥离字幕句并强制“纯画面零文字零字幕零水印”
  - 逐段实时核算官方返回 completion_tokens 精确花费（@46元/M tokens）
  - 严格 --max-budget-cny 熔断保护 + 断点续传 + 绝不硬编码/记录 API Key
"""
import argparse
import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "06_Seedance Prompt_1_W" / "EP01_Clips"
LEDGER_FILE = OUT_DIR / "ep01_ledger.json"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_DEFAULT = "doubao-seedance-2-5-flash-261115"
PRICE_PER_M = 46.0  # 官方 Seedance 2.5 Flash 不含视频输入: 46元/百万tokens
BASE_STYLE = (
    "中国院线文艺剧情片实拍质感，35mm柯达Vision3 200T电影胶片，适度胶片颗粒与空气透视，"
    "真实自然光，皮肤保留真实毛孔与自然血色绝不磨皮，衣物布料带自然磨损与延迟二次运动，"
    "东方美学克制构图，【铁律：纯电影画面，画面中绝对不要出现任何文字、中英文字幕、片名、印章、边框或水印】。"
)

SEGMENTS = [
    {
        "id": "P01",
        "title": "晨雾入寨（开篇纯净无字版）",
        "script_ref": "SH_001",
        "mode": "i2v",
        "duration": 6,
        "first_frame": "07_Video Reference_1_W/images/ref_SH_001_haohuohong_dawn.png",
        "refs": [],
        "prompt": (
            f"{BASE_STYLE}"
            "高空航拍极其缓慢稳健前推（≤3度/秒）。7月上旬盛夏清晨的贵州惠水好花红村："
            "青灰喀斯特锥形峰丛间薄白晨雾轻柔流动，初升朝阳投下流动的温暖金色丁达尔光束；"
            "青瓦干栏式布依木楼错落山脚，几缕炊烟斜斜升起与晨雾缠绕；大片青绿色夏季稻浪梯田微微起伏，"
            "前景石墙边未熟青黄刺梨果枝叶随轻风微颤；右下角湿润青石板路上，挑水村民稳步缓行、扁担随步伐微微起伏。"
            "声音：安静清澈的山村清晨环境音，清脆山雀晨鸣、轻柔山风、远处一声鸡鸣，绝无人声说话或旁白。"
        ),
        "subtitles": [
            (0.4, 2.8, "date", "七月上旬 · 黔南惠水 · 好花红村"),
            (3.0, 5.7, "poem", "暧暧远人村，依依墟里烟"),
        ],
    },
    {
        "id": "P02",
        "title": "染布巨浪（复用已验收 SH_002）",
        "script_ref": "SH_002",
        "mode": "reuse",
        "reuse_path": "06_Seedance Prompt_1_W/Seedance_Clips/shot_002.mp4",
        "duration": 4,
        "prompt": "(复用已验证零瑕疵 shot_002.mp4)",
        "subtitles": [],
    },
    {
        "id": "P03",
        "title": "染坊描花与橘猫",
        "script_ref": "SH_003–SH_005",
        "mode": "r2v",
        "duration": 10,
        "refs": [
            ("03_Assets_1_W/images/ref_ayou_front.png", "阿柚正面定妆"),
            ("03_Assets_1_W/images/ref_ayou_34.png", "阿柚侧颜梨涡"),
        ],
        "prompt": (
            f"{BASE_STYLE}"
            "单场景三镜头自然剪辑，人物严格保持与图1、图2中同一位24岁布依族姑娘阿柚完全一致"
            "（素颜自然血色、黑发低髻仅插一支素银簪、靛蓝立领刺绣袖口布依上衣、深靛百褶裙、沾淡淡蓝靛印的旧米色帆布围裙，指缝有洗不净的淡蓝靛痕）。"
            "0-4秒（俯视微距特写）：老木染坊条案上，小铜锅里琥珀色枫香油与牛油微微冒热气泛细泡，阿柚指缝沾淡蓝靛痕的手悬腕执竹管毛笔，在白棉布上稳稳画出流畅反光的卷草花纹。"
            "4-7秒（平视近景缓慢推近）：清晨暖金侧光照亮阿柚低头描花的侧脸，睫毛投下细影、额角微汗，她唇角轻扬露出浅浅梨涡，用极轻柔的气声哼唱一段悠扬质朴的贵州民歌无词小调。"
            "7-10秒（平视中景缓摇）：阿柚起身拎起一匹新染蓝白枫香染布走向院坝木晾杆，双手抖开挂稳，动作有重量感；一只中华田园橘猫轻快从她脚边窜上老木窗台，尾巴轻扫裙角。"
            "声音：毛笔刮布细微沙沙声、极轻柔清澈的女声气声哼鸣、布料抖动声与清晨鸟鸣。"
        ),
        "subtitles": [],
    },
    {
        "id": "P04",
        "title": "远客沈东乘车进寨",
        "script_ref": "SH_006–SH_008",
        "mode": "r2v",
        "duration": 10,
        "refs": [
            ("03_Assets_1_W/images/ref_shendong_34.png", "沈东定妆"),
            ("03_Assets_1_W/images/ref_shendong_front.png", "沈东正面"),
        ],
        "prompt": (
            f"{BASE_STYLE}"
            "三镜头连贯剪辑，男主严格保持与图1、图2中同一位25岁中国青年编辑沈东完全一致"
            "（清隽斯文、干净短发、细框圆角金属眼镜、浅灰棉麻衬衫袖口微挽、深色休闲长裤、斜挎磨旧米褐帆布包、胸挂露铜磨损的复古银黑胶片相机）。"
            "0-3.5秒（高空远景侧移）：清晨薄雾未散的贵州青山盘山公路呈S形，一辆质朴的乡村中巴班车缓缓驶来，在好花红布依村口小站停稳扬起一点微尘。"
            "3.5-7秒（手持呼吸感全景跟拍）：沈东下车踏上被岁月磨圆的湿润青石板村巷，边走边好奇仰望青瓦木楼飞檐与屋檐悬挂的玉米辣椒串，路过晾满蓝白染布的老院墙时放慢半步多看了一眼。"
            "7-10秒（平视近景）：沈东在一栋质朴木构农家书屋的木门台阶前站定，习惯性抬手用衣角/指尖轻轻擦拭胸前胶片相机镜头，没有立刻拍照，深吸一口清晨空气抿嘴微笑，伸手推开木门，门缝漏出一线温暖金光。"
            "声音：班车引擎渐远声、鞋底踏青石板脚步声、远处鸡鸣与木门吱呀推开声，无人声说话。"
        ),
        "subtitles": [],
    },
    {
        "id": "P05",
        "title": "农家书屋初遇 · 问题清单",
        "script_ref": "SH_009–SH_013",
        "mode": "r2v",
        "duration": 12,
        "refs": [
            ("03_Assets_1_W/images/ref_shendong_34.png", "沈东"),
            ("03_Assets_1_W/images/ref_ayou_front.png", "阿柚"),
        ],
        "prompt": (
            f"{BASE_STYLE}"
            "乡村木构农家书屋内四镜头连贯剪辑，清晨金色阳光透过老木窗棂斜射成几道温暖光柱，细小浮尘缓缓飘动。"
            "人物严格锁定：男主沈东与图1完全一致（25岁细框圆角眼镜浅灰衬衫磨旧帆布包复古相机），女主阿柚与图2完全一致（24岁靛蓝立领布依上衣旧米色帆布围裙素银簪梨涡）。"
            "严格保持180度轴线：双人同框时沈东恒在画面左侧、阿柚恒在画面右侧！"
            "0-3秒（全景）：书屋长桌旁，左侧沈东卸下帆布包将一摞图书码齐，摊开随身旧布面采访本；右侧木门处阿柚怀抱一摞旧书轻快侧身进门，好奇挑眉走近两步，低头瞥见他摊开的本子。"
            "3-5.5秒（俯视特写）：斜射阳光照在翻毛起皱的旧采访本纸页上，页上布满手写蓝黑钢笔笔记与划改痕迹（模糊自然笔迹无需清晰字体）。画外阿柚用清亮好奇的年轻女声轻声笑问：“全是问题呀？”"
            "5.5-9秒（平视双人近景，沈东左、阿柚右）：沈东被撞见心事微微一怔，不好意思地合上采访本，耳根微微泛红，抬手轻推眼镜腼腆微笑回答：“职业病，我是出版社编辑。”右侧阿柚歪头打量他，眼里满是促狭笑意，梨涡浮现。"
            "9-12秒（中景）：阿柚抱着旧书利落转身朝右侧敞开的木门走了两步，忽然回头梨涡绽开、下巴朝寨子方向轻轻一扬，俏皮清亮地说：“活的文化嘛——跟我来！”沈东愣了一下慌忙抓起本子和帆布包追出去。"
            "声音：真实自然的中文普通话生活化对白口型同步（年轻书卷气男声与爽朗贵州姑娘女声），夹杂翻书轻响、木地板轻脚步声。"
        ),
        "subtitles": [
            (3.2, 5.2, "dlg", "全是问题呀？"),
            (6.0, 8.8, "dlg", "职业病，我是出版社编辑。"),
            (9.4, 11.7, "dlg", "活的文化嘛——跟我来！"),
        ],
    },
    {
        "id": "P06",
        "title": "染坊学染 · 断线风筝与轻触",
        "script_ref": "SH_014–SH_022",
        "mode": "r2v",
        "duration": 12,
        "refs": [
            ("03_Assets_1_W/images/ref_shendong_34.png", "沈东"),
            ("03_Assets_1_W/images/ref_ayou_34.png", "阿柚"),
        ],
        "prompt": (
            f"{BASE_STYLE}"
            "布依族传统老木染坊四镜头连贯剪辑，天光从青瓦缝隙漏下几束柔光，浮尘游动；左侧是大口幽深靛蓝染缸，右侧是老木长条案，四周垂挂成排蓝白枫香染布。"
            "严格锁定人物：左侧沈东（图1，细框眼镜浅灰衬衫挽袖）、右侧阿柚（图2，靛蓝立领布依上衣旧帆布围裙素银簪梨涡、指缝淡蓝靛痕），180度轴线不变。"
            "0-3秒（中景）：阿柚将蘸热枫香油的毛笔递给沈东，沈东拘谨地坐到条案前，握笔手势僵硬，阿柚抱臂立在右侧忍俊不禁。"
            "3-6秒（俯视特写切双人近景）：沈东抖抖索索落笔，在白布上画出一条歪歪斜斜、像纸鸢却尾巴断线的油线。阿柚弯腰看布忍笑打趣：“风筝掉进染缸了？”沈东回头嘴硬带笑：“断线的，飞远没回来。”阿柚听到后笑意轻轻顿了半拍。"
            "6-9.5秒（轻微升格柔缓特写）：阿柚指缝沾淡蓝靛痕的手从右侧轻轻覆上左侧沈东握笔的手背纠正握姿（五指完整自然无畸变），指腹轻触停顿半拍；两人随即像被烫到般迅速分开，沈东慌忙低头继续描，阿柚整理围裙系带放软声音轻叮咛：“手要稳……”"
            "9.5-12秒（院坝中景横摇）：午后暖光漫进染坊院坝，两块蓝白布并排挂上木晾杆（左为工整卷草纹，右为歪斜断线风筝），沈东（左）与阿柚（右）并肩仰头看风吹布动，嘴角同时翘起。"
            "声音：染缸轻滴水声、毛笔轻刮布声、自然克制的中文生活化对白与轻笑、院坝微风吹布声。"
        ),
        "subtitles": [
            (3.4, 4.7, "dlg", "风筝掉进染缸了？"),
            (4.7, 6.0, "dlg", "断线的，飞远没回来。"),
            (7.8, 9.3, "dlg", "手要稳……"),
        ],
    },
    {
        "id": "P07",
        "title": "走寨识俗 · 热糍粑与全寨帮工",
        "script_ref": "SH_023–SH_026",
        "mode": "r2v",
        "duration": 10,
        "refs": [
            ("03_Assets_1_W/images/ref_shendong_front.png", "沈东"),
            ("03_Assets_1_W/images/ref_ayou_front.png", "阿柚"),
        ],
        "prompt": (
            f"{BASE_STYLE}"
            "布依村寨午后温暖自然光两段连贯纪实风格剪辑。严格锁定人物：沈东（图1，浅灰衬衫细框眼镜磨旧帆布包胶片相机，居左）与阿柚（图2，靛蓝立领布依衣旧帆布围裙素银簪，居右）。"
            "0-5秒（青石村巷跟拍）：两人走在古朴青石巷里，巷口一位满脸笑纹、头缠青布帕的慈祥布依老阿婆热情拦住沈东，不由分说把两块还冒白汽的热糍粑塞进他手里，爽朗笑着说：“客人进寨就是客，吃！”沈东捧着烫手糍粑不好意思摸口袋想掏钱，阿婆摆摆手头也不回地转身走开，阿柚在一旁笑出甜美梨涡。"
            "5-10秒（晒场全景缓摇转中景）：染坊外晒场上，七八位朴实布依乡邻喊着整齐有力的号子合力抬起一根粗壮新杉木晒柱，稳稳立进柱坑，妇人笑着端来凉茶，孩子在旁拍手。阿柚站在人堆边侧头对沈东自然笑着说：“一家有事，全寨来帮。”沈东放下相机看着热闹人群，眼神深受触动。"
            "声音：热情朴实的中文方言感普通话、乡邻抬木号子“嘿哟——起！”、欢笑声与村寨烟火气。"
        ),
        "subtitles": [
            (1.6, 3.6, "dlg", "客人进寨就是客——吃！"),
            (7.2, 9.4, "dlg", "一家有事，全寨来帮。"),
        ],
    },
    {
        "id": "P08",
        "title": "黄昏稻田 · 第一次交心",
        "script_ref": "SH_031–SH_034",
        "mode": "r2v",
        "duration": 12,
        "refs": [
            ("03_Assets_1_W/images/ref_shendong_34.png", "沈东"),
            ("03_Assets_1_W/images/ref_ayou_34.png", "阿柚"),
        ],
        "prompt": (
            f"{BASE_STYLE}"
            "7月盛夏黄昏稻田三镜头诗意连贯剪辑，夕阳金色漫射光温柔铺满大片【青绿色】抽穗扬花的夏季稻浪（绝不是秋天金黄！），远景青灰喀斯特峰丛与晚霞暖云。"
            "严格锁定人物与180度轴线：沈东（图1，细框眼镜浅灰衬衫，恒居画面左侧），阿柚（图2，靛蓝布依衣旧帆布围裙素银簪，恒居画面右侧）。"
            "0-3.5秒（近景）：阿柚半蹲在田埂边指尖轻拂青绿稻穗，细白稻花落在腕上；左侧沈东坐田埂上按住被风吹翻的旧采访本，目光悄悄溜向她的侧影又腼腆收回。"
            "3.5-8.5秒（双人中近景缓慢推近）：两人隔着一掌宽距离并肩坐在田埂上望向稻浪。沈东摩挲本子边角放低声音认真说：“我这次来，带了一本子问题。”阿柚先是一怔，随即弯起眼睛微笑，指尖轻攥了一下围裙系带，望向远处峰丛轻声而坚定地回答：“巧了，我想让枫香染走出大山。”"
            "8.5-12秒（远景大全景，固定微缓）：风起，青绿稻浪层层翻涌推向山脚，一只白鹭低空掠过稻尖；两人并坐田埂的小小背影安稳地置于画面右下三分线处，安静留白。"
            "声音：晚风吹过稻浪的沙沙声、远处归鸟轻鸣、低缓真诚的中文对白，克制温柔。"
        ),
        "subtitles": [
            (4.0, 6.1, "dlg", "我这次来，带了一本子问题。"),
            (6.4, 8.6, "dlg", "巧了，我想让枫香染走出大山。"),
            (9.0, 11.6, "poem", "稻花香里说丰年"),
        ],
    },
    {
        "id": "P09",
        "title": "夜院清茶 · 碰杯定行黎平",
        "script_ref": "SH_035–SH_038",
        "mode": "r2v",
        "duration": 10,
        "refs": [
            ("03_Assets_1_W/images/ref_shendong_34.png", "沈东"),
            ("03_Assets_1_W/images/ref_ayou_front.png", "阿柚"),
        ],
        "prompt": (
            f"{BASE_STYLE}"
            "布依木楼夜晚院坝三镜头连贯剪辑，屋檐下一盏暖黄灯笼为唯一主光源，只温柔照亮小木方桌、两人面部与茶杯，四周暗部保留丰富胶片层次，虫鸣四起，偶有一两星微弱萤火虫掠过老石墙。"
            "严格锁定人物与180度轴线：沈东（图1，浅灰衬衫细框眼镜磨旧帆布包，恒居画面左侧），阿柚（图2，靛蓝立领布依衣素银簪梨涡，恒居画面右侧）。"
            "0-2.5秒（全景）：静谧夜院坝，小方桌上两只粗瓷茶杯袅袅冒着热气，两人隔桌对坐，橘猫蜷在旁边条凳上打盹。"
            "2.5-7.2秒（过肩近景交替）：先越过沈东左肩拍阿柚，她双手捧着温热粗瓷茶杯轻吹茶面，抬眼映着暖灯随口试探道：“明天，我送布去黎平。”切越过阿柚右肩拍沈东，他几乎是抢着身体前倾、一手先按住帆布包带，急切带笑说：“捎上我呗，工钱我帮你搬布！”说完推了推眼镜不好意思地笑。"
            "7.2-10秒（俯视微距特写）：暖灯下两只带生活磕痕的粗瓷茶杯被两双手举起在桌面上轻轻一磕相碰，热气被震得微颤，画外阿柚干脆利落轻笑两个字：“成交。”茶雾慢慢升腾弥漫。"
            "声音：夏夜清脆虫鸣、自然亲切的中文对白、粗瓷茶杯清脆轻碰“叮”声与女孩爽朗轻笑。"
        ),
        "subtitles": [
            (3.0, 4.9, "dlg", "明天，我送布去黎平。"),
            (5.1, 7.1, "dlg", "捎上我呗——工钱，我帮你搬布！"),
            (7.8, 9.6, "dlg", "成交。"),
        ],
    },
]


def img_to_data_url(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def http_json(url: str, headers: dict, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')}") from e


def run_segment(seg: dict, api_key: str, model: str, resolution: str, overwrite: bool) -> dict:
    sid = seg["id"]
    out_mp4 = OUT_DIR / f"EP01_{sid}.mp4"
    if seg["mode"] == "reuse":
        import shutil
        src = ROOT / seg["reuse_path"]
        if not out_mp4.exists() or overwrite:
            shutil.copy2(src, out_mp4)
        print(f"  [REUSE] {sid} ({seg['title']}) -> {out_mp4.name} (¥0.00)", flush=True)
        return {"id": sid, "status": "reused", "tokens": 0, "est_cny": 0.0, "file": str(out_mp4)}

    if out_mp4.exists() and not overwrite:
        print(f"  [SKIP]  {sid} 已存在: {out_mp4.name}", flush=True)
        return {"id": sid, "status": "skipped", "tokens": 0, "est_cny": 0.0, "file": str(out_mp4)}

    base_url = "https://ark.cn-beijing.volces.com/api/v3"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    content = [{"type": "text", "text": seg["prompt"]}]
    body = {
        "model": model,
        "content": content,
        "resolution": resolution,
        "duration": int(seg["duration"]),
        "generate_audio": True,
        "watermark": False,
    }
    if seg["mode"] == "i2v":
        ff = ROOT / seg["first_frame"]
        content.append({"type": "image_url", "image_url": {"url": img_to_data_url(ff)}, "role": "first_frame"})
    elif seg["mode"] == "r2v":
        body["ratio"] = "16:9"
        for rel_p, _lbl in seg["refs"]:
            rp = ROOT / rel_p
            content.append({"type": "image_url", "image_url": {"url": img_to_data_url(rp)}, "role": "reference_image"})

    t0 = time.time()
    task = http_json(f"{base_url}/contents/generations/tasks", headers, body)
    tid = task["id"]
    print(f"  [SUBMIT] {sid} | {seg['mode'].upper()} | {seg['duration']}s {resolution} | {seg['title']} | task={tid}", flush=True)

    for i in range(300):
        time.sleep(5)
        st = http_json(f"{base_url}/contents/generations/tasks/{tid}", headers)
        status = st.get("status", "")
        if i % 6 == 0 and status not in ("succeeded", "failed", "canceled", "expired"):
            print(f"    ... {sid} [{int(time.time()-t0)}s] status={status}", flush=True)
        if status == "succeeded":
            vurl = (st.get("content") or {}).get("video_url")
            usage = st.get("usage") or {}
            with urllib.request.urlopen(vurl, timeout=300) as resp:
                out_mp4.write_bytes(resp.read())
            tok = int(usage.get("completion_tokens") or usage.get("total_tokens") or 0)
            cny = round(tok * PRICE_PER_M / 1e6, 3)
            mb = out_mp4.stat().st_size / (1024 * 1024)
            print(f"  ✓ DONE  {sid} | {mb:.2f}MB | {int(time.time()-t0)}s | tokens={tok} | ¥{cny:.3f}", flush=True)
            return {
                "id": sid, "title": seg["title"], "script_ref": seg["script_ref"],
                "mode": seg["mode"], "duration": seg["duration"], "resolution": resolution,
                "model": model, "task_id": tid, "status": "succeeded",
                "usage": usage, "tokens": tok, "est_cny": cny,
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "file": str(out_mp4),
            }
        if status in ("failed", "canceled", "expired"):
            raise RuntimeError(f"{sid} 生成失败 ({status}): {st}")
    raise TimeoutError(f"{sid} 超时: {tid}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="all", help="如 P01,P03 或 all")
    ap.add_argument("--resolution", default="720p", choices=["480p", "720p", "1080p"])
    ap.add_argument("--max-budget-cny", type=float, default=105.0)
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dump-meta", action="store_true")
    args = ap.parse_args()

    meta_path = OUT_DIR / "ep01_story_plan.json"
    meta_path.write_text(json.dumps(SEGMENTS, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.dump_meta:
        print("Saved:", meta_path)
        return

    want = None if args.ids.lower() == "all" else {x.strip().upper() for x in args.ids.split(",")}
    chosen = [s for s in SEGMENTS if (want is None or s["id"] in want)]
    est = sum((0 if (s["mode"] == "reuse" or ((OUT_DIR / f"EP01_{s['id']}.mp4").exists() and not args.overwrite)) else s["duration"] * 1.002) for s in chosen)
    print(f"EP01 选中 {len(chosen)} 段 | 预估新增消耗: ¥{est:.2f} | 熔断上限: ¥{args.max_budget_cny:.2f}", flush=True)
    for s in chosen:
        print(f"  - {s['id']} ({s['mode']}, {s['duration']}s): {s['title']} [{s['script_ref']}]")
    if args.dry_run:
        return

    api_key = os.environ.get("ARK_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("缺少 ARK_API_KEY 环境变量")
    model = os.environ.get("ARK_SEEDANCE_MODEL", MODEL_DEFAULT)

    ledger = json.loads(LEDGER_FILE.read_text(encoding="utf-8")) if LEDGER_FILE.exists() else []
    spent = 0.0
    for s in chosen:
        proj = 0.0 if s["mode"] == "reuse" else s["duration"] * 1.08
        if s["mode"] != "reuse" and (not (OUT_DIR / f"EP01_{s['id']}.mp4").exists() or args.overwrite):
            if spent + proj > args.max_budget_cny:
                print(f"达到本轮熔断上限 ¥{args.max_budget_cny:.2f}，安全停止于 {s['id']} 之前。", flush=True)
                break
        res = run_segment(s, api_key, model, args.resolution, args.overwrite)
        if res["status"] == "succeeded":
            spent = round(spent + res["est_cny"], 3)
            ledger.append(res)
            LEDGER_FILE.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  ==> 本轮累计实耗: ¥{spent:.3f} / 上限 ¥{args.max_budget_cny:.2f}", flush=True)
    print(f"ALL REQUESTED SEGMENTS DONE! Total spent this run: ¥{spent:.3f}", flush=True)


if __name__ == "__main__":
    main()
