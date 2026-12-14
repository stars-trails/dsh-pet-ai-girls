# dsh-pet-gpt-dragon 🐉

面向 [dsh-pet](https://github.com/PC2005-cloud/dsh-pet) 的 **GPT 白龙娘（GPT 龙娘）** 自定义桌宠角色包（Pet Pack）存档仓库，收录 **v1** 与 **v2** 两个完整版本以及本地开源图生视频（ComfyUI + Wan2.2 FLF2V + LightX2V 4-Step LoRA + HSV 绿幕去绿边抠像归一化）复现脚本。

> **二次创作致谢**：本项目为基于 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet) 制作与归档的自定义角色包，遵循原作者的二次创作署名约定。

<p align="center">
  <img src="assets/gpt-dragon-avatar.png" width="180" alt="GPT龙娘头像">
  <img src="v2/keyframes/v1_v2_sleep_trio.png" width="540" alt="v1 与 v2 比例及熟睡对齐对比">
</p>

---

## 版本一览

### `v1/` — 初版（原图 ~2.0 头身 · 16 段动画）
- 保留原三视图 2.0 头身大头 Q 版比例（`size: 420`）
- 包含 **16 段** 640×360、24fps、VP9-Alpha 透明 `.webm`：
  - 基础：`idle`、`turn`、`drag`、`glide`
  - 点击 / 日常 / 碰撞：`bow`、`spark`、`proud`、`tailoops`、`recharge`、`bonk`
  - 工作状态：`orbit`、`prism`、`guard`
  - 睡觉三段接力：`sleep_in` → `sleep_loop` → `sleep_out`

### `v2/` — 社区人设重制版（修长 ~2.8 头身 · 19 段人设动画）
- 将头身比调整为更修长的 ~2.8 头身（`size: 360`，与同系列 Claude / GLM 桌宠尺寸统一）
- 围绕社区 **「豪门傲娇白龙前辈 + 巨龙爱财囤金 + 稳稳接住你 + 幻觉 / 重置卡 / 过载瘫坐反差萌」** 人设全新设计 **19 段**动画与配套人设台词：
  - 基础 4 段：`idle`、`turn`、`glide`、`drag`
  - 点击互动 4 段：`catch`（稳稳接住）、`hoard_gold`（囤金币）、`tsundere`（叉腰傲娇）、`tail_pat`（龙尾拍地）
  - 日常整活 4 段：`hallucinate`（一本正经胡说冒问号）、`reset_card`（掏出重置卡）、`overload_slump`（算力过载冒烟瘫坐）、`preen_wings`（打理龙翼）
  - 工作状态 3 段：`work_think`、`work_busy`、`work_review`（等待/成功/出错分别联动 `idle` / `hoard_gold` / `overload_slump`）
  - 碰撞 & 睡觉 4 段：`bonk`、`sleep_in` → `sleep_loop` → `sleep_out`

---

## 效果预览（v2 代表动作）

| 囤金币 (`hoard_gold`) | 稳稳接住 (`catch`) |
|---|---|
| ![hoard_gold](v2/previews/hoard_gold_preview.png) | ![catch](v2/previews/catch_preview.png) |

| 一本正经胡说 (`hallucinate`) | 算力过载瘫坐 (`overload_slump`) |
|---|---|
| ![hallucinate](v2/previews/hallucinate_preview.png) | ![overload_slump](v2/previews/overload_slump_preview.png) |

| 算力全开 (`work_busy`) | 抱尾入睡 (`sleep_in`) |
|---|---|
| ![work_busy](v2/previews/work_busy_preview.png) | ![sleep_in](v2/previews/sleep_in_preview.png) |

---

## 安装到 `dsh-pet`

以安装 `v2` 为例（想换回 `v1` 把路径里的 `v2` 改成 `v1` 即可）：

1. 将 `assets/gpt-dragon-character.png`、`assets/gpt-dragon-avatar.png` 复制到 `$DSH_HOME/dsh-pet/pet/`；
2. 将 `v2/gpt-dragon-config.json` 和整个 `v2/gpt-dragon-animation/` 目录复制到 `$DSH_HOME/dsh-pet/pet/`；
3. 重启 DSH，或在现有桌宠右键菜单点击 **「重载配置」** 即可生效。

---

## 目录结构

```
├── assets/         # 角色三视图与头像
├── v1/             # v1 完整角色包（config + 16 个透明 webm + 关键帧 + 预览图）
├── v2/             # v2 完整角色包（config + 19 个透明 webm + 关键帧 + 预览图）
└── scripts/        # ComfyUI Wan2.2 FLF2V 批量生成 + HSV 抠像去绿边 + 统一比例转码脚本
```

## 制作流水线说明

所有动画均由本地 **NVIDIA RTX A4000 (16GB VRAM)** 运行开源模型免费生成：
- **模型**：`Wan2.2-I2V-A14B` (`Q4_K_M` GGUF HighNoise + LowNoise) + `LightX2V 4-Step LoRA` + `WanFirstLastFrameToVideo` 首尾帧锁定
- **后处理**（`scripts/process_greenscreen.py`）：HSV 绿幕抠像 + 白发去绿边（Despill）+ 锁定 `idle` 站立比例与地面线归一化（2160×1215）+ 640×360 VP9-Alpha（CRF 26, 24fps）转码
