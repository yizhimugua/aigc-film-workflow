# -*- coding: utf-8 -*-
"""
06_Seedance Prompt_1_W/ep01_cinema_runner.py
《贵州之恋 · 第一章：好花红初遇》70 秒院线级连贯微电影生成器
架构：
  - P01 (6s, 已就绪): 纯净无字好花红晨雾航拍 (I2V)
  - P02 (4s, 已就绪): 染坊院坝“开场即浪” (I2V)
  - ACT_1 (20s, t2v): 描花哼歌 → 沈东进寨 → 农家书屋初遇问题清单
  - ACT_2 (20s, reference_video 引用 ACT_1): 染坊学画断线风筝 → 指尖轻触 → 热糍粑 → 全寨帮工
  - ACT_3 (20s, reference_video 引用 ACT_1): 黄昏青绿稻田第一次交心 → 夜院清茶碰杯定行黎平
"""
import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "06_Seedance Prompt_1_W" / "EP01_Clips"
LEDGER = OUT_DIR / "ep01_cinema_ledger.json"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL = "doubao-seedance-2-5-flash-261115"
CHAR_LOCK = (
    "【人物外观与服饰铁律】"
    "女主阿柚：24岁贵州布依族姑娘，眉眼清澈灵动、素颜自然红润、笑有甜美梨涡，黑发挽低发髻仅插一支素雅简约银簪（严禁夸张苗族大银冠），"
    "穿靛蓝立领布依上衣（袖口细密传统刺绣）、深靛百褶长裙，系沾有淡淡蓝靛印的旧米色帆布围裙，指缝有洗不净的淡蓝靛痕。"
    "男主沈东：25岁清隽斯文中国青年编辑，干净短发，戴细框圆角金属眼镜，穿浅灰棉麻衬衫（袖口微挽）、深色休闲长裤，"
    "斜挎磨旧米褐帆布包，胸挂有磨损包浆的复古银黑胶片相机，比阿柚高约半头。"
    "【180度轴线铁律】双人同框时沈东恒在画面左侧、阿柚恒在画面右侧，严禁越轴换边。"
)
STYLE_LOCK = (
    "【电影画质与纯净画面铁律】中国院线文艺剧情片实拍质感，35mm柯达Vision3 200T胶片，适度胶片颗粒与空气透视，"
    "自然光效与真实暗部层次，皮肤保留真实毛孔与微汗绝不磨皮，衣物布料具重量感与延迟二次运动，东方美学三分法留白构图。"
    "严禁画面中出现任何文字、中英文字幕、台词条、片名、印章、黑边、画框或水印！只输出100%纯净满屏16:9电影画面！"
)

ACTS = {
    "ACT_1": {
        "title": "描花 · 进寨 · 农家书屋初遇",
        "script_ref": "SH_003–SH_013",
        "duration": 20,
        "use_ref_act": None,
        "prompt": (
            f"{STYLE_LOCK}{CHAR_LOCK}"
            "以下为20秒连续多镜头叙事短片，镜头之间采用自然电影硬切与流畅节奏，7月上旬盛夏清晨温暖金色自然光："
            "【0-4秒｜染坊描花】老木染坊条案俯视特写切平视近景：小铜锅里琥珀色枫香油融化泛细泡，阿柚（指缝淡蓝靛痕）悬腕执竹管毛笔在白棉布上画出流畅反光卷草纹；"
            "切近景她低头描花，晨光映亮鼻尖细汗，唇角微扬梨涡若隐若现，极轻气声哼唱两句质朴无词的贵州山歌小调，一只橘猫轻快跳过窗台。"
            "【4-9秒｜远客进寨】高空远景一辆质朴乡村中巴班车沿青翠山路停在好花红布依村口；切手持呼吸感跟拍，沈东背磨旧帆布包、胸挂复古相机踏上湿润青石板村巷，"
            "仰望青瓦木楼与屋檐玉米辣椒串；切近景他在古老木构农家书屋门前站定，习惯性轻擦相机镜头，微笑推开吱呀木门，暖金光线从门缝漏出。"
            "【9-13秒｜书屋偶遇】书屋内金色晨光透过木窗棂切出斜射光柱与游动浮尘。左侧沈东在老木长桌旁码齐图书并摊开翻毛旧布面采访本；"
            "右侧阿柚怀抱一摞旧书轻快侧身进门，好奇走近两步低头瞥见他摊开的本子。切俯视特写：旧纸页布满模糊自然的手写蓝黑钢笔笔记与划改。"
            "画外阿柚用清亮好奇的年轻女声轻声笑问：“全是问题呀？”"
            "【13-17秒｜初识腼腆】平视双人近景（沈东在左、阿柚在右，隔桌角相对）：沈东被撞见心事微微一怔，腼腆合上采访本，耳根微红，抬手轻推眼镜羞涩微笑回答：“职业病，我是出版社编辑。”"
            "右侧阿柚歪头打量他，眼里满是促狭笑意，梨涡浮现。"
            "【17-20秒｜邀约出门】中景：阿柚抱书利落转身朝右侧敞开的木门走两步，俏皮回头、梨涡绽开、下巴朝外轻轻一扬清亮说：“活的文化嘛——跟我来！”"
            "沈东愣了一下慌忙抓起本子和帆布包追出去。"
            "【声音】真实自然生活化中文普通话对白与口型同步（年轻书卷气温和男声、爽朗贵州年轻女声），搭配毛笔刮布声、青石板脚步声、木门吱呀声与翻书声，无背景播音腔。"
        ),
    },
    "ACT_2": {
        "title": "染坊学染断线风筝 · 热糍粑与全寨帮工",
        "script_ref": "SH_014–SH_026",
        "duration": 20,
        "use_ref_act": "ACT_1",
        "prompt": (
            f"{STYLE_LOCK}{CHAR_LOCK}"
            "【强一致性延续】严格延续参考视频中的同一位男主沈东（左侧，细框眼镜浅灰衬衫磨旧帆布包复古相机）与同一位女主阿柚（右侧，靛蓝立领布依衣旧米色帆布围裙素银簪梨涡），"
            "保持完全一致的面部特征、发型、服装与两人原本的声音声线，延续柯达200T温暖自然胶片色调。"
            "以下为20秒连续多镜头叙事短片，盛夏上午至午后自然光："
            "【0-4秒｜初进染坊】布依传统老木染坊全景，青瓦缝隙漏下几束温暖天光与浮尘，左侧大口幽深靛蓝染缸，右侧老木长条案，成排蓝白枫香染布垂挂如蓝森林。"
            "阿柚把蘸热枫香油的毛笔递给沈东，沈东拘谨坐下挽起衬衫袖口，握笔僵硬。"
            "【4-8.5秒｜断线风筝】俯视特写：沈东抖抖索索落笔，在白布上画出歪歪斜斜、尾巴线尾断开的纸鸢油线。切双人近景（沈东左、阿柚右），"
            "阿柚弯腰看布忍笑打趣：“风筝掉进染缸了？”沈东回头嘴硬带笑：“断线的，飞远没回来。”阿柚听到后笑意轻轻顿了半拍。"
            "【8.5-12.5秒｜指尖轻触】柔缓微距特写：阿柚沾淡蓝靛痕的手从右侧轻轻覆上左侧沈东握笔的手背纠正握姿（五指完整自然无畸变），指腹相触停顿半拍；"
            "两人随即像被烫到般迅速分开，各自低头掩饰笑意，阿柚整理围裙系带放软声音轻叮咛：“手要稳……”切院坝中景，卷草纹布与断线风筝布并排挂上晾杆迎风微动。"
            "【12.5-16.5秒｜阿婆塞热糍粑】午后温暖青石村巷跟拍：巷口一位满脸笑纹、头缠青布帕的慈祥布依老阿婆热情拦下沈东，不由分说往他手里塞了两块冒热气的糍粑，"
            "爽朗笑着说：“客人进寨就是客，吃！”沈东捧着烫手糍粑慌忙掏钱，阿婆摆手大步走远，阿柚抱臂笑出梨涡。"
            "【16.5-20秒｜全寨帮工】晒场全景横摇：七八位朴实布依乡邻喊着整齐号子“嘿哟——起！”合力抬起一根粗壮新杉木晒柱稳稳立进柱坑，妇人递茶、满场欢笑。"
            "阿柚侧头对沈东自然笑着说：“一家有事，全寨来帮。”沈东缓缓放下相机，眼神深受触动。"
            "【声音】真实自然生活化中文对白与原声线延续、毛笔刮布声、微风吹布声、热糍粑巷口烟火声与齐整抬木号子声。"
        ),
    },
    "ACT_3": {
        "title": "黄昏青绿稻田交心 · 夜院清茶碰杯定行",
        "script_ref": "SH_031–SH_038",
        "duration": 20,
        "use_ref_act": "ACT_1",
        "prompt": (
            f"{STYLE_LOCK}{CHAR_LOCK}"
            "【强一致性延续】严格延续参考视频中的同一位男主沈东（恒居画面左侧，细框眼镜浅灰衬衫磨旧帆布包复古相机）与同一位女主阿柚（恒居画面右侧，靛蓝立领布依衣旧米色帆布围裙素银簪梨涡），"
            "保持完全一致的面部特征、发型、服装与两人原本的声音声线，延续柯达200T电影胶片质感。"
            "以下为20秒连续多镜头叙事短片，完成从盛夏黄昏到静谧夏夜的情绪过渡："
            "【0-4秒｜黄昏稻花】7月盛夏黄昏金色漫射光铺满大片【青绿色】抽穗扬花的夏季稻浪（严禁秋天金黄色！），远景青灰喀斯特峰丛。"
            "阿柚（右）半蹲田埂指尖轻拂青绿稻穗，细白稻花随风飘落；沈东（左）坐田埂上按住被风吹翻的旧采访本，目光悄悄偷看她的侧影又腼腆收回。"
            "【4-9.5秒｜第一次交心】双人中近景缓推（沈东左、阿柚右，隔一掌宽并坐田埂望向稻浪）。沈东摩挲本子边角放低声音认真说：“我这次来，带了一本子问题。”"
            "阿柚先是一怔，随即弯眼微笑，指尖轻攥一下围裙系带望向远山峰丛轻声而坚定地说：“巧了，我想让枫香染走出大山。”"
            "【9.5-12秒｜稻浪定格】远景大全景：晚霞暖金，晚风掀起青绿稻浪层层翻涌，一只白鹭低空掠过稻尖，两人并坐田埂的小小背影安稳地置于右下三分线。"
            "【12-17.5秒｜夜院清茶】叠化/切至静谧布依木楼夜院坝，屋檐下一盏暖黄灯笼为唯一主光源，小木方桌两杯粗瓷清茶热气交织上升，橘猫蜷在条凳打盹，偶有萤火虫掠过。"
            "过肩近景交替：右侧阿柚双手捧温热粗瓷茶杯轻吹茶面，抬眼映着暖灯随口试探道：“明天，我送布去黎平。”"
            "切左侧沈东急切身体前倾、一手先按住帆布包带笑着抢话：“捎上我呗，工钱我帮你搬布！”"
            "【17.5-20秒｜碰杯成交】俯视微距特写：暖灯下两只带细小磕痕的粗瓷茶杯被两双手同时举起轻轻一磕相碰，热气被震得微颤，画外阿柚干脆爽朗轻笑两个字：“成交。”茶雾袅袅升起。"
            "【声音】黄昏稻浪风声、夏夜清脆虫鸣、克制温柔的中文对白（延续原声线）、粗瓷茶杯清脆轻碰“叮”声与轻笑。"
        ),
    },
}


def http_json(url: str, headers: dict, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')}") from e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--act", choices=["ACT_1", "ACT_2", "ACT_3"], required=True)
    ap.add_argument("--resolution", default="720p", choices=["480p", "720p", "1080p"])
    ap.add_argument("--no-ref-video", action="store_true", help="强制纯 t2v（若 reference_video 不可用）")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    api_key = os.environ.get("ARK_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("缺少 ARK_API_KEY")

    out_mp4 = OUT_DIR / f"EP01_{args.act}.mp4"
    if out_mp4.exists() and not args.overwrite:
        print(f"[SKIP] {out_mp4.name} 已存在")
        return

    spec = ACTS[args.act]
    ledger = json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}
    content = [{"type": "text", "text": spec["prompt"]}]
    used_ref = False
    if spec["use_ref_act"] and not args.no_ref_video:
        ref_rec = ledger.get(spec["use_ref_act"]) or {}
        ref_url = ref_rec.get("video_url", "")
        if ref_url:
            content.append({"type": "video_url", "video_url": {"url": ref_url}, "role": "reference_video"})
            used_ref = True
            print(f"  [REF] 挂载 {spec['use_ref_act']} 官方视频直链进行角色与声线锁定！", flush=True)
        else:
            print(f"  [WARN] 未找到 {spec['use_ref_act']} 的 video_url，降级为纯 t2v", flush=True)

    body = {
        "model": MODEL,
        "content": content,
        "resolution": args.resolution,
        "ratio": "16:9",
        "duration": int(spec["duration"]),
        "generate_audio": True,
        "watermark": False,
    }
    base = "https://ark.cn-beijing.volces.com/api/v3"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    t0 = time.time()
    task = http_json(f"{base}/contents/generations/tasks", headers, body)
    tid = task["id"]
    mode_tag = "R2V(video)" if used_ref else "T2V"
    print(f"[SUBMIT] {args.act} | {mode_tag} | {spec['duration']}s {args.resolution} | {spec['title']} | task={tid}", flush=True)

    for i in range(360):
        time.sleep(6)
        st = http_json(f"{base}/contents/generations/tasks/{tid}", headers)
        status = st.get("status", "")
        if i % 5 == 0 and status not in ("succeeded", "failed", "canceled", "expired"):
            print(f"  ... {args.act} [{int(time.time()-t0)}s] status={status}", flush=True)
        if status == "succeeded":
            vurl = (st.get("content") or {}).get("video_url", "")
            usage = st.get("usage") or {}
            with urllib.request.urlopen(vurl, timeout=300) as resp:
                out_mp4.write_bytes(resp.read())
            tok = int(usage.get("total_tokens") or usage.get("completion_tokens") or 0)
            rate = 28.0 if used_ref else 46.0
            cny = round(tok * rate / 1e6, 3)
            mb = out_mp4.stat().st_size / (1024 * 1024)
            print(f"✓ DONE {args.act} | {mb:.2f}MB | {int(time.time()-t0)}s | usage={usage} | rate={rate:.0f}元/M | est=¥{cny:.3f}", flush=True)
            ledger[args.act] = {
                "act": args.act, "title": spec["title"], "script_ref": spec["script_ref"],
                "mode": mode_tag, "duration": spec["duration"], "resolution": args.resolution,
                "model": MODEL, "task_id": tid, "video_url": vurl,
                "usage": usage, "rate_per_m": rate, "est_cny": cny,
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "file": str(out_mp4),
            }
            LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
            return
        if status in ("failed", "canceled", "expired"):
            raise RuntimeError(f"{args.act} 失败 ({status}): {st}")
    raise TimeoutError(f"{args.act} 超时: {tid}")


if __name__ == "__main__":
    main()
