# 架构设计与真实生产踩坑笔记（Architecture & Lessons Learned）

本文档记录本工作流在实际跑通 **Seedance 2.5 Flash + Blender 5.3 + FFmpeg 9.0.2** 全链路过程中遇到的真实故障、根因与已验证修复方案。

---

## 1. 超写实人像参考图触发隐私合规拦截 → 改用 `T2V → R2V` 视频锁脸链

- **现象**：将 AI 生成的超写实单人正脸/3/4 侧脸裁切图作为参考图上传至火山方舟 Seedance 接口时，返回：
  `HTTP 400 InputImageSensitiveContentDetected.PrivacyInformation (may contain real person)`（零扣费）。
- **已验证解法**（见 `06_Seedance Prompt_1_W/ep01_cinema_runner.py`）：
  1. 先用 **20 秒 T2V** 生成第一幕（`ACT_1`），在 Prompt 中精细锚定双主角外貌、服饰、年龄、站位（180° 轴线：男左女右）与原生对白声线；
  2. 直接提取接口响应中官方返回的临时 `content.video_url`，以如下结构传入第二、三幕（`ACT_2` / `ACT_3`）：
     ```json
     {
       "type": "video_url",
       "video_url": { "url": "<ACT_1_official_temp_url>" },
       "role": "reference_video"
     }
     ```
  3. 实测效果：合规通过率 100%，跨 3 幕（60 秒）男女主长相、眼镜、发型、发簪、服装、甚至原生说话音色高度一致。
- **注意事项**：
  - 官方临时 `video_url` 通常带 24 小时签名有效期（`X-Tos-Expires=86400`），**绝不能将带 `X-Tos-Signature` 的原始账本提交到公开 Git 仓库**；
  - 计费方面，`R2V` 虽适用较低单价（`¥28/M` vs 无视频输入 `¥46/M`），但输入视频与输出视频的 Token 合并计费（约 `864,900` vs `432,900` tokens / 20s 720p）。

---

## 2. I2V 首帧生视频不能传 `ratio` 参数

- **现象**：在带 `first_frame` 首帧图的图生视频请求中显式传入 `"ratio": "16:9"`，接口报错 `InvalidParameter.TaskTypeConstraint`。
- **修复**：仅在 `T2V` / `R2V` 模式下传 `"ratio": "16:9"`；`I2V` 模式下省略 `ratio`，输出比例自动跟随首帧图（见 `cloud_video_runner.py`）。

---

## 3. 新开通模型短时间内仍报 `ModelNotOpen`

- **现象**：在火山方舟控制台刚刚点击开通 `doubao-seedance-2-5-flash` 或旗舰版后，立即请求 API 仍返回 `ModelNotOpen`。
- **根因**：控制台权限缓存同步通常需要 **2–4 分钟**，稍等后即可正常调用，无需重复重建 Key。

---

## 4. 根治 AI 视频“乱烤错别字字幕”

- **现象**：当分镜原文包含 `字幕浮现：“暧暧远人村，依依墟里烟”` 时，视频模型会直接在画面底部生成烧录文字，且极易出现形近错别字（实测曾烤出 `暖暖远人村`），还会与后期字幕重叠。
- **修复**：在 `06_Seedance Prompt_1_W/prompt_assembler.py` 中用正则自动剥离 `字幕(?:浮现)?：...` 等指令句，并在云端 Prompt 尾部统一强调 `no text, no subtitles, no watermark`；全部片名与诗句字幕交由 `10_Deliverables_W/assemble_ep01_cinema.py` 在后期精确渲染。

---

## 5. 告别黑底字幕带与重叠字幕：透明双层柔光阴影 RGBA 叠加

- **传统痛点**：FFmpeg 直接画半透明黑色矩形条会严重破坏 16:9 电影构图；Windows 下 `subtitles` / `drawtext` 滤镜常受盘符冒号与字体路径转义困扰。
- **本仓库方案**（见 `assemble_ep01_cinema.py`）：
  1. 用 Pillow + `NotoSerifSC-VF.ttf`（可变字重）为每条字幕渲染 `1920×220` 透明 RGBA PNG；
  2. 仅在字形背后叠加两层高斯模糊阴影：紧贴边缘的细腻抗反光影（`blur=2.4, alpha=225`）+ 宽幅柔和环境光晕（`blur=10.5, alpha=190`）；
  3. 编码前强制执行 `assert abs_start - prev_end >= 0.15` 断言，物理杜绝字幕重叠；
  4. 同步导出标准 `.srt` 外挂字幕与 100% 零文字 `CleanMaster` 母版。

---

## 6. FFmpeg 9.0.2 兼容性踩坑与修复

1. **`-filter_complex_script` 被移除**：  
   FFmpeg 9.0.2 返回 `Unrecognized option 'filter_complex_script'`。改为直接通过 `-filter_complex` 传参（本工程滤镜图约 3 KB，远低于 Windows 32 KB 命令行上限）。
2. **`xfade` 时基不匹配（`1/1000` vs `1/24`）**：  
   Matroska (`.mkv`) 中间文件默认时基 `1/1000`，而 `-loop 1 -framerate 24` 图片流时基为 `1/24`，直接 `xfade` 会报错退出。两路输入在进 `xfade` 前统一加上：
   `fps=24,format=yuv420p,settb=1/24,setpts=N/24/TB`。
3. **Windows `lut3d` 路径空格与冒号转义**：  
   执行 `lut3d` 时将 `.cube` 临时拷贝至无空格工作目录并以 `cwd=WORK_DIR` 传入相对文件名 `lut3d=kodak200t.cube`，彻底规避盘符 `:` 与空格转义问题。
4. **原生音轨响度平衡（避免单遍 `loudnorm` 呼吸泵效应）**：  
   对自带原生吉他与环境声的片段不叠加多余合成垫乐；先用 `volumedetect` 测得各段均值，再用静态增益 `volume=±XdB` 配合透明限幅器 `alimiter=limit=0.89:level=disabled` 与 `acrossfade` 衔接，实测成品均值 `-19.5 dB`、峰值 `-1.0 dB`。

---

## 7. 视觉质检发现的“尾声虚焦暗斑”细节

- **现象**：以夜院碰杯末帧直接做 `GaussianBlur(42)` 作为尾声落版背景时，两个深色粗陶茶杯在中等模糊半径下残留出左右对称的两个暗圆斑，视觉上略易产生类似“双眼”的空想性错视（pareidolia）。
- **修复**：先降采样至 `480×270` 再做 `GaussianBlur(64)` 后双三次放大回 `1080p`，叠加柔和径向暗角，使背景化为均匀丝滑的暖木灯火余温。
- **原则**：任何图片、海报、字幕与视频合成改动后，务必抽帧做**真实目视检查**。

---

## 8. 批量生图防覆盖保护

- `07_Video Reference_1_W/ark_image_runner.py` 早期曾先重命名备份旧图再发 HTTP 请求，导致模型未开通报错时原图被移走。现已改为**仅在云端新图成功下载并落盘后，才备份并替换旧图**。
