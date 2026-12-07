# 01_Project Instruction_1_W — 项目总控指导书（Gemini 4 Neon 平替架构）

## 一、从 ROAYER 的 ChatGPT 工作流到 Antigravity + Gemini 4 Neon 映射表

| 原博主流程（ChatGPT Projects） | 本项目落地方式（Gemini 4 Neon + 本地工程） | 优势 |
| --- | --- | --- |
| `00_Project Base_1_M`（🚫不对话） | `00_Project Base_1_W/` 八大只读文件夹 | 文件级单一事实源，跨会话零遗忘、零漂移 |
| `00_MIRO_1_M`（只存资产） | `00_MIRO_1_W/miro_asset_board.html` | 零收费、本地秒开、支持拖拽缩放与分类检视 |
| `01_Project Instruction_1/2_M` | 本目录 SOP + 收费审批门禁 | 明确总控边界，避免未经确认触发外部扣费 |
| `02_Script_1_M` | `02_Script_1_W/` + 自动审计脚本 | 精确校验 153 镜 / 600s / 18 旁白 / 景别冲突 |
| `03_Assets_1_M` & `03_Assets_2_M` | 拆半目录 + 内置图像生成模型实绘 | 主角道具与奶奶场景拆分，视觉审美统一柯达 200T |
| `04_Storyboard_1_M` | `04_Storyboard_1_W/` + CSV/JSON/MD | Excel/WPS 直接审阅，支持联络表可视化 |
| `05_3D Blender_1_W`（Windows 卫星机） | **本机 Blender 5.3.0** Python 自动化建白模 | 真实 `.blend` 可二次调机位，硬锁定火塘/染坊/金顶空间 |
| 工作画布（接入模型 · 真正工作区） | `Production_Canvas_W/production_canvas.html` | 单镜视角串联 `06→07→08→Seedance→09`，一键复制 |
| `06_Seedance Prompt_1_M` | `06_Seedance Prompt_1_W/` + 153 独立包 + API 脚本 | **一镜一新**，单包仅载入当前镜必需上下文 |
| `07_Video Reference_1_M` | `07_Video Reference_1_W/` | 机位调整与首帧控制专用概念参考图 |
| `08_Nano Reference_1_M`（线稿·4K） | `08_Nano Reference_1_W/` | OpenCV 4K 线稿提取 + Nano Banana 4K 提示词 |
| `09_Color Grade_5_M`（PS / 达芬奇） | `09_Color Grade_1_W/` | 6 套标准 `.cube` 3D LUT + FFmpeg 自动校色 |

## 二、「三员工短上下文隔离」执行铁律（复刻 05:49 章节）
博主指出：若把 `视频提示词 + 概念图 + 线稿/背影` 塞进同一个对话，**context 很快就会满**，导致人物/空间记忆衰退、提示词变水。本项目采用 **“一镜一新 · 三员工组合”**：
- **员工 06（视频提示词专员）**：只读 `00_Project Base` 对应单镜 JSON + 该镜涉及角色片段，输出 Seedance / MiniMax 提示词；**绝不**在 06 窗口贴大图或聊调色。
- **员工 07（首帧概念图专员）**：仅在**需要首帧锁定或调整机位**时启动，接收 06 的单镜提示词 + 05 白模图 + 03 角色卡，产出 16:9 电影首帧。
- **员工 08（香蕉 4K 线稿专员）**：接收 05 白模 / 07 概念图，输出 4K 线稿与精细质感重绘参考（`Nano Banana Prompt`）。
- **员工 09（校色与合成专员）**：只处理已定稿视频帧/MP4，应用对应场景 `.cube` LUT、胶片颗粒、旁白避让混音与字幕烧录。

## 三、本机硬件分工结论
- **GPU**：`Intel(R) Arc(TM) 140T GPU (16GB)`（移动集成/核显架构，无 NVIDIA CUDA 算力）
- **适合本机免费完成**：Blender 5.3.0 3D 白模建模与 EEVEE/Workbench 渲染、OpenCV 4K 线稿提取、3D LUT 生成与 FFmpeg 校色/剪辑/字幕合成、edge-tts 中文旁白生成、HTML 双画布运行。
- **建议云端模型完成**：153 镜 1080p/4K 电影级图生视频（Seedance 2.0 / 2.5 或 MiniMax 海螺 Hailuo API），见 `02_paid_services_confirmation.md`。

## 四、推荐分批制片节奏（严格控成本）
1. **第 0 批 · 免费全片预演（已完成/本轮交付）**：全资产 + 3D 白模 + 关键概念图 + 153 镜提示词 + LUT + 旁白 + 600s 预演视频。
2. **第 1 批 · 黄金 5 镜试水（约 ¥15–¥35）**：先只跑 `SH_001`（好花红晨雾航拍）、`SH_002`（染布巨浪）、`SH_053`（火塘全景）、`SH_094`（梵净山云海）、`SH_144`（旧布落泪）确认审美与模型稳定性。
3. **第 2 批 · 场景一或高潮预告片 15–20 镜（约 ¥60–¥150）**：验证双人 180° 轴线、人物五官一致性、对白口型与火塘锚点。
4. **第 3 批 · 全片 153 镜量产**：确认方案后再批量跑全片（按 1.5–2× 抽卡系数留足预算）。
