# Subagent 三员工短上下文角色模板（05_Skills）

复刻 ROAYER 05:49 章节 **“一个对话组合，三个员工一起；一镜一新，缩短上下文”**。
在 Antigravity 中对任意镜头做精修时，可按以下极简 Prompt 启动独立短上下文子智能体：

## 员工 06：视频提示词专员（`06_Seedance Prompt`）
- **输入**：仅喂 `06_Seedance Prompt_1_W/per_shot_packs/SH_XXX.txt`（约 1KB，绝不喂整份剧本！）。
- **任务**：按用户反馈微调运镜/表演/物理动作，输出新版 Seedance / MiniMax 提示词与负面词。

## 员工 07：首帧概念图专员（`07_Video Reference`）
- **触发条件**：仅当**需要锁定首帧或调整机位**时调用（复刻 04:29 原则）。
- **输入**：员工 06 输出的单镜提示词 + 对应角色卡 +（如有）`05_3D Blender_1_W/renders/` 白模机位图。
- **任务**：调用 `image-generator` 生成 16:9 柯达 200T 首帧参考图。

## 员工 08：香蕉 4K 线稿专员（`08_Nano Reference`）
- **输入**：`05` 3D 白模图或 `07` 概念图。
- **任务**：运行 `08_Nano Reference_1_W/generate_lineart_4k.py` 提取 4K 线稿，或基于 `nano_banana_prompts_153.md` 做 4K 精细纹理重绘参考。

## 员工 09：校色与合成专员（`09_Color Grade`）
- **输入**：云端返回的 `shot_XXX.mp4` + 对应场景 `.cube` LUT。
- **任务**：应用 LUT、胶片颗粒、检查前后镜光影连续性，运行 `10_Deliverables_W/rebuild_final_video.py`。
