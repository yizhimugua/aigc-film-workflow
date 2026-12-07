# AIGC Film Workflow · 工业化短片生产工作流

> **End-to-end AIGC short-film production pipeline** — Read-only project base, 3-agent short-context isolation, Blender 3D white-box 180° axis locking, Seedance 2.5 `T2V → R2V reference_video` actor/voice consistency chaining, procedural Kodak Vision3 200T `.cube` 3D LUTs, offline dual HTML canvases, and zero-black-bar cinema subtitle assembly.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](requirements.txt)
[![Blender 5.x](https://img.shields.io/badge/Blender-3D%20White--Box-F5792A.svg)](05_3D%20Blender_1_W/)
[![LUTs: 33x33x33 .cube](https://img.shields.io/badge/LUTs-7%20Kodak%20200T%20.cube-b88428.svg)](09_Color%20Grade_1_W/luts/)

![主视觉电影海报 · 晨雾丁达尔光](10_Deliverables_W/posters/Guizhou_of_Love_Poster_Dawn_16x9.png)

---

## 项目简介 / Overview

本仓库是一套经过真实短片制片验证的 **AIGC 影视工业化生产工作流**（基于 Windows + Python + Blender + FFmpeg + 云端视频模型）。

- **架构致谢**：目录分层、`00_Project Base` 只读事实源、双画板分离与“三员工短上下文隔离（一镜一新）”理念复刻并工程化改造自抖音创作者 **ROAYER** 的《`Log4 工作流分享`》（[原视频链接](https://www.douyin.com/video/7713769629168045355)），使用 **Google Antigravity + Gemini 4 Neon** 与本地自动化脚本替代原流程中的手工 ChatGPT Projects 管理。
- **开箱即用**：已将全部 18 个 Python 脚本改为跨平台相对路径（`Path(__file__)`），附带 **7 套标准 `33×33×33` Adobe `.cube` 3D LUT**、**3 套可编辑 Blender 3D 白模 `.blend` 与 9 张渲染图**、**两个零 CDN 离线交互式 HTML 画板**（内置 6 镜示例数据）、**3 张院线风 16:9 海报**与**全链路实测踩坑笔记**。
- **版权与轻量化说明**：为保护未发表原创剧本版权并保持仓库轻量（约 `31.6 MB`），本仓库**不包含**《贵州之恋》完整 153 镜剧本原文、大体积 `.mp4/.wav` 音视频及个人临时签名链接；所有脚本均提供干净模板，替换为你自己的剧本即可运行。

---

## 视觉成果展示 / Showcase

### 1. 第一章 1080p 正式放映版 6 帧抽检（`0px` 顶部信息条 · `0px` 底部黑带）

> 展示天空透明片名与暗朱砂“黔”印、修正后的诗句悬浮字幕、三幕跨镜头双主角容貌/服装/声线锁定、52% Kodak 200T 柔和胶片调色，以及柔焦暖木余韵落版。

![第一章正式放映版 6 帧质检总览](04_Storyboard_1_W/contact_sheets/ep01_cinema_final_qc_sheet.png)

### 2. 院线风 16:9 电影海报（由 `build_cinema_posters.py` 程序化排版）

| 枫香染布掀浪（竖排构图） | 高山云海背影（右上留白避让） |
| :---: | :---: |
| ![海报 Wave](10_Deliverables_W/posters/Guizhou_of_Love_Poster_Wave_16x9.png) | ![海报 CloudSea](10_Deliverables_W/posters/Guizhou_of_Love_Poster_CloudSea_16x9.png) |

### 3. Blender 3D 白模与 180° 轴线锁定（`05_3D Blender_1_W/`）

| 深夜火塘全景空间锚点 | 火塘三机位 180° 轴线俯视图 | 金顶双峰构图校验 |
| :---: | :---: | :---: |
| ![火塘全景](05_3D%20Blender_1_W/renders/wb_S02_SH053_firepit_master.png) | ![火塘轴线俯视](05_3D%20Blender_1_W/renders/wb_S02_TOP_180axis_plan.png) | ![金顶白模](05_3D%20Blender_1_W/renders/wb_S05_SH094_summit_wide.png) |

---

## 核心工作流架构 / Architecture

```mermaid
flowchart LR
    Base["00_Project Base\n(只读事实源 · 禁止直接对话)"]
    Miro["00_MIRO\n(纯资产点阵白板 · 不跑生成)"]
    Script["02_Script\n剧本解析 / 自动审计 / 精确补丁"]
    Assets["03_Assets _1 / _2\n拆半防爆上下文"]
    Blender["05_3D Blender\n参数化白模 / 180°轴线"]
    Canvas["Production_Canvas\n离线交互生产工作台"]
    Emp6["06 提示词专员\n一镜一新 · 去内置字幕正则"]
    Emp7["07 概念图专员\n首帧与机位控制"]
    Emp8["08 4K 线稿专员\nOpenCV 暖纸墨线稿"]
    Cloud["云端视频模型\nT2V -> R2V reference_video\n锁脸 · 锁服 · 锁声线"]
    Grade["09_Color Grade\nKodak 200T .cube 3D LUT"]
    Final["10_Deliverables\n透明悬浮字幕 / 柔焦落版 / 内嵌海报"]

    Script --> Base
    Assets --> Base
    Base --> Miro
    Base --> Canvas
    Blender --> Canvas
    Canvas --> Emp6 & Emp7 & Emp8
    Emp6 & Emp7 & Emp8 --> Cloud
    Cloud --> Grade --> Final
```

### 五段式命名规范
`[版本号][任务编号]_[任务内容]_[员工号]_[设备]`
- 示例：`00_Project Base_1_W`、`03_Assets_1_W`、`03_Assets_2_W`、`06_Seedance Prompt_1_W`
- **设备代号**：`_M` = macOS / `_W` = Windows
- **员工号拆半原则**：当单类资产或镜头过多时拆分为 `_1` / `_2`，缩短单个对话上下文，防止大模型遗忘与审美漂移。

---

## 目录导航 / Repository Layout

| 目录 / 文件 | 职责说明 | 本仓库内含 |
| --- | --- | --- |
| `00_Project Base_1_W/` | **只读单一事实源**（8 大固定记忆文件夹，🚫 严禁直接对话） | 完整骨架、生产法规、交接单模板、JSON/MD 示例与 **6 个核心 Python 脚本** |
| `00_MIRO_1_W/` | **纯资产画布**（只看资产，不跑生成） | `miro_asset_board.html`（双击 `file://` 秒开） |
| `Production_Canvas_W/` | **模型生产工作台**（情绪曲线、三员工提示词一键复制） | `production_canvas.html`（内置 6 镜示例，零外部 CDN） |
| `01_Project Instruction_1_W/` | 总控指导 SOP、短上下文分工、付费 API 预算门禁 | 2 份完整 Markdown 指南 |
| `02_Script_1_W/` | 剧本存放与自动化审计目录 | `script_template.example.md` 格式模板 |
| `03_Assets_1_W/` & `_2_W/` | 拆半资产目录（主角道具 vs 配角群像/场景） | 分工说明（预留 `images/`） |
| `04_Storyboard_1_W/` | 分镜与视觉质检联络表 | **3 张实测质检总览图** |
| `05_3D Blender_1_W/` | Blender 参数化 3D 白模与 180° 轴线校验 | `build_whiteboxes.py` + **3 个 `.blend`** + **9 张 Cycles PNG** |
| `06_Seedance Prompt_1_W/` | 提示词组装、云端 API 调度与 R2V 锁脸连贯拍摄 | `prompt_assembler.py`、`cloud_video_runner.py`、`ep01_cinema_runner.py`、`ep01_story_runner.py` + 脱敏账本 |
| `07_Video Reference_1_W/` | 云端生图补齐/重绘管线（下载成功后再备份替换） | `ark_image_runner.py` |
| `08_Nano Reference_1_W/` | OpenCV 4K (`3840×2160`) 暖纸墨线稿提取 | `generate_lineart_4k.py` |
| `09_Color Grade_1_W/` | 程序化 3D LUT 生成与批量校色 | `generate_luts_and_grade.py` + **7 套标准 `.cube` 3D LUT** |
| `10_Deliverables_W/` | 电影级成片精剪、海报排版、预演与一键换片 | `assemble_ep01_cinema.py`、`build_cinema_posters.py` 等 5 个脚本 + **3 张 16:9 海报** + 示例 `.srt` |
| `docs/ARCHITECTURE_AND_LESSONS.md` | 真实生产避坑手册 | Seedance 合规锁脸、FFmpeg 9 变更、错字根治等 |

---

## 三大实战工程亮点 / Key Highlights

1. **合规锁脸 + 锁服 + 锁声线：`T2V → R2V reference_video` 链式拍摄**  
   直接上传超写实单人肖像做参考图易触发 `InputImageSensitiveContentDetected.PrivacyInformation` 拦截。本工作流在 [ep01_cinema_runner.py](06_Seedance%20Prompt_1_W/ep01_cinema_runner.py) 中先生成第一幕 `20s T2V`（建立双主角容貌、服装、音色与胶片影调），再将平台返回的 `video_url` 以 `role: "reference_video"` 传入后续两幕 `20s R2V`，合规通过且跨幕人物与声音高度统一。
2. **彻底告别 PPT 黑底封面与底部黑带字幕**  
   在 [assemble_ep01_cinema.py](10_Deliverables_W/assemble_ep01_cinema.py) 中：
   - 取消黑底工程参数片头，改为开场 `0.0s` 直接渐入实景 + `NotoSerifSC` 透明天空片名浮层；
   - 字幕使用 **透明 RGBA PNG + 双层柔光光学阴影**（紧贴描边软影 + 宽幅环境光晕，只跟字形走，无矩形黑框），并强制 `assert gap >= 0.15s` 杜绝重叠；
   - 同步输出 **纯净无字母版（CleanMaster）** 与对齐的 **外挂 `.srt`**，并通过 `-disposition:v:1 attached_pic` 零重编码内嵌主海报作为 MP4 文件封面缩略图。
3. **7 套即插即用 Kodak Vision3 200T `.cube` 3D LUT**  
   位于 [09_Color Grade_1_W/luts/](09_Color%20Grade_1_W/luts/)，标准 `33×33×33` Adobe `.cube` 格式，可直接导入 **DaVinci Resolve / Premiere Pro / Photoshop / 剪映 / FFmpeg**（建议视频精剪时按 `45%–55%` 强度混合以保留肤色与夜戏自然层次）。

---

## 实测费用参考（EP01 约 70 秒连贯短片）

> 以下为 `doubao-seedance-2-5-flash-261115`（720p + 原生立体声音轨）真实脱敏账本数据，详见 [ep01_cinema_ledger.example.json](06_Seedance%20Prompt_1_W/EP01_Clips/ep01_cinema_ledger.example.json)（实际计费以火山方舟官方实时刊例为准）。

| 片段 | 模式 | 时长 | Tokens | 单价 | 实耗（元） |
| --- | --- | ---: | ---: | ---: | ---: |
| 开篇航拍 `P01` | I2V | 6s | 130,180 | ¥46 / M | ¥5.99 |
| 第一幕 `ACT_1` | T2V | 20s | 432,900 | ¥46 / M | ¥19.91 |
| 第二幕 `ACT_2` | R2V (`reference_video`) | 20s | 864,900 | ¥28 / M | ¥24.22 |
| 第三幕 `ACT_3` | R2V (`reference_video`) | 20s | 864,900 | ¥28 / M | ¥24.22 |
| **合计** | 1 I2V + 1 T2V + 2 R2V | **66s** | **2,292,880** | — | **¥74.34** |

> 注：R2V 视频输入虽享受 `¥28/M` 较低单价，但输入与输出 Token 合并计费（约 2×），因此 20s R2V 约 `¥24.22` vs 20s T2V 约 `¥19.91`。

---

## 快速开始 / Quick Start

### 1. 安装依赖
```bash
git clone https://github.com/yizhimugua/aigc-film-workflow.git
cd aigc-film-workflow
pip install -r requirements.txt
```

### 2. 直接体验离线双画板（零费用）
双击打开：
- 资产白板：`00_MIRO_1_W/miro_asset_board.html`
- 生产工作台：`Production_Canvas_W/production_canvas.html`

修改示例 JSON 后可随时一键重建画板：
```bash
python "00_Project Base_1_W/05_Skills/build_canvases.py"
```

### 3. 本地免费工具链（LUT / 4K 线稿 / Blender 白模 / 海报）
```bash
# 重新生成 7 套 Kodak 200T .cube 3D LUT
python "09_Color Grade_1_W/generate_luts_and_grade.py"

# 从白模或概念图批量提取 4K (3840x2160) 暖纸墨线稿
python "08_Nano Reference_1_W/generate_lineart_4k.py"

# 后台运行 Blender 重建 3 套 3D 白模与渲染图（需安装 Blender 4.x/5.x）
blender --background --python "05_3D Blender_1_W/build_whiteboxes.py"
```

### 4. 接入云端视频生成 API（需自备 Key，支持 `--dry-run` 预演）
```powershell
# PowerShell 临时设置环境变量（切勿写入代码或提交 Git）
$env:ARK_API_KEY = "your_volcengine_ark_api_key_here"

# 先用 --dry-run 核对 Prompt 与预算上限（零扣费）
python "06_Seedance Prompt_1_W/cloud_video_runner.py" --provider seedance --shots 1,2 --dry-run
```

### 5. 1080p 柯达调色 + 无黑带悬浮字幕精剪
将你的 5 段素材放入 `06_Seedance Prompt_1_W/EP01_Clips/`（或按需修改 `CLIPS` 与 `raw_cues`）后运行：
```bash
python "10_Deliverables_W/assemble_ep01_cinema.py"
```
> 更多排错经验与底层原理请阅读 [docs/ARCHITECTURE_AND_LESSONS.md](docs/ARCHITECTURE_AND_LESSONS.md)。

---

## 致谢与许可 / Credits & License

- 工作流分层思想参考自抖音创作者 **ROAYER**《`Log4 工作流分享`》。
- 字体排版脚本默认调用开源字体 **Noto Serif SC（思源宋体）**（Windows 下可从 Google Fonts / Adobe 免费获取 `NotoSerifSC-VF.ttf`，缺失时自动回退至系统宋体）。
- 本仓库代码、脚本、模板与程序化 `.cube` LUT 采用 **[MIT License](LICENSE)** 开源。
