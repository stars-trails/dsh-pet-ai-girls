# dsh-pet-gpt-dragon 🐉📚

面向 [dsh-pet](https://github.com/PC2005-cloud/dsh-pet)（以及 OpenAI Codex 桌面端 Pets）的自定义桌宠角色包存档仓库，收录：
- **GPT 白龙娘（GPT 龙娘）**：`v1 / v2 / v3` 三个完整 `dsh-pet` 版本 + Codex 桌面端精灵图版（`codex-pet/gpt-dragon/`）
- **Claude 大小姐（小克）**：`claude/` 全套 19 段精修人设版 `dsh-pet` 角色包
- 配套本地开源图生视频复现脚本（ComfyUI + Wan2.2 + LightX2V 4-Step LoRA + HSV 绿幕去绿边抠像 + 时序稳色防闪烁 + 10 秒优雅悬空钟摆）

> **二次创作致谢**：本项目为基于 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet) 制作与归档的自定义角色包，遵循原作者的二次创作署名约定。

<p align="center">
  <img src="assets/gpt-dragon-avatar.png" width="180" alt="GPT白龙娘头像">
  &nbsp;&nbsp;&nbsp;
  <img src="claude/claude-small-avatar.png" width="180" alt="Claude大小姐头像">
</p>

---

## 角色包一览

### 1. GPT 白龙娘（`gpt-dragon`）

#### `v3/` — 体态精修版（19 段人设动画，推荐）
- 保留原画清冷纯白仙气与圆润可爱的 Q 版安定感，精细微调头身与轮廓比例，使整体仪态更协调舒展
- 完整搭载全部 **19 段**社区人设动作与台词（`idle` / `turn` / `glide` / `drag` / `catch` / `hoard_gold` / `tsundere` / `tail_pat` / `hallucinate` / `reset_card` / `overload_slump` / `preen_wings` / `work_think` / `work_busy` / `work_review` / `bonk` / `sleep_in` / `sleep_loop` / `sleep_out`）
- 全套素材经过逐帧分位数时序稳色以消除切帧亮度闪烁，拖拽动作升级为 10 秒清冷仙子悬空钟摆，并优化了随机动作触发权重

#### `codex-pet/gpt-dragon/` — Codex 桌面端 Pets v2 精灵图版
- 由 `v3` 稳色动画抽帧拼合而成，严格遵循 Codex Pets v2 规范（`1536×2288` 无损透明 WebP，8 列 × 11 行，单格 `192×208`，含 9 种状态动作 + 16 方向视线追踪）
- 针对 Codex 固定帧率做了极缓余弦呼吸窗口采样（`spritesheet_calm.webp`），复制到 `~/.codex/pets/gpt-dragon/` 即可使用

#### `v1/` & `v2/` — 历史归档版本
- `v1/`：初版原图 ~2.0 头身（16 段透明动画）
- `v2/`：社区人设初版 ~2.8 修长头身（19 段透明动画）

---

### 2. Claude 大小姐（`claude/`，`claude-small`）

#### `claude/` — 古典书卷大小姐精修版（19 段人设动画，推荐）
- 橘色长卷发、温暖琥珀眼眸、太阳花与黑米白流苏发饰、米白黑橘维多利亚礼裙、怀抱酒红色烫金精装书
- 与 GPT 白龙娘 `v3` 严格共享同一站立高度与地面线（`2160×1215` 归一化，`size: 360`），左右同屏完全齐平
- 全套 **19 段**人设动作与「Claude 大小姐」专属台词：
  - 基础 4 段：`idle`（抱书呼吸）、`turn`（提裙转身）、`walk`（小步漫步）、`drag`（10 秒端庄护书悬空钟摆）
  - 互动 4 段：`greet`（古典问候礼）、`refuse`（安全护栏·优雅竖指拒答）、`eureka`（灵感乍现）、`one_more_thing`（「只补充一句」话痨比划）
  - 日常 4 段：`read_book`（开卷细读）、`write_notes`（橘金羽毛笔批注）、`fix_code_tears`（含泪改代码）、`sleepy_nod`（读困了打盹惊醒）
  - 工作状态 3 段：`work_think`、`work_code`（书页跃出暖金星芒写代码）、`work_review`（逐行严谨审阅）
  - 碰撞 & 睡觉 4 段：`bonk`（轻撞护书）、`sleep_in` → `sleep_loop` → `sleep_out`（抱书坐睡三段接力）
- 全套经过 **A 档明度微提亮 + 暖杏橘校色 + 分位数时序稳色**，画面通透明快、切帧无闪烁

---

## 效果预览

### GPT 白龙娘（`v3`）

| 稳稳接住 (`catch`) | 囤金币 (`hoard_gold`) | 清冷悬空拖拽 (`drag` · 10s) |
|---|---|---|
| ![catch](v3/previews/catch_preview.png) | ![hoard_gold](v3/previews/hoard_gold_preview.png) | ![drag](v3/previews/drag_preview.png) |

### Claude 大小姐（`claude`）

| 优雅拒答 (`refuse`) | 写一段代码 (`work_code`) | 护书悬空拖拽 (`drag` · 10s) |
|---|---|---|
| ![refuse](claude/previews/refuse_preview.png) | ![work_code](claude/previews/work_code_preview.png) | ![claude-drag](claude/previews/drag_preview.png) |

| 开卷细读 (`read_book`) | 含泪改代码 (`fix_code_tears`) | 抱书入睡 (`sleep_in`) |
|---|---|---|
| ![read_book](claude/previews/read_book_preview.png) | ![fix_code_tears](claude/previews/fix_code_tears_preview.png) | ![sleep_in](claude/previews/sleep_in_preview.png) |

---

## 安装说明

### 安装到 `dsh-pet`
- **安装 GPT 白龙娘（`v3`）**：将 `assets/gpt-dragon-character.png`、`assets/gpt-dragon-avatar.png`、`v3/gpt-dragon-config.json` 和 `v3/gpt-dragon-animation/` 复制到 `$DSH_HOME/dsh-pet/pet/`；
- **安装 Claude 大小姐（`claude`）**：将 `claude/claude-small-character.png`、`claude/claude-small-avatar.png`、`claude/claude-small-config.json` 和 `claude/claude-small-animation/` 复制到 `$DSH_HOME/dsh-pet/pet/`；
- 重启 DSH，或在现有桌宠右键菜单点击 **「重载配置」** 即可生效。

### 安装到 OpenAI Codex 桌面端
- 将整个 `codex-pet/gpt-dragon/` 目录复制到 `~/.codex/pets/gpt-dragon/`；
- 重启 Codex 桌面端，在 `Settings → Appearance → Pets`（或输入 `/pet`）中选择 **GPT龙娘** 即可启用。

---

## 目录结构

```
├── assets/          # GPT 白龙娘三视图与头像
├── v1/              # GPT 白龙娘 v1 归档（16 段透明 webm）
├── v2/              # GPT 白龙娘 v2 归档（19 段透明 webm）
├── v3/              # GPT 白龙娘 v3 推荐版（19 段稳色透明 webm + 10s 悬空拖拽）
├── claude/          # Claude 大小姐推荐版（19 段稳色透明 webm + 10s 悬空拖拽 + 关键帧 + 预览图）
├── codex-pet/       # OpenAI Codex 桌面端 Pets v2 精灵图包
└── scripts/         # ComfyUI Wan2.2 批量生成 + HSV 绿幕去绿边 + 分位数时序稳色 + 物理钟摆 + Codex 精灵图转换脚本
```

## 制作流水线说明

所有动画均由本地 **NVIDIA RTX A4000 (16GB VRAM)** 运行开源模型免费生成：
- **模型**：`Wan2.2-I2V-A14B` (`Q4_K_M` GGUF HighNoise + LowNoise) + `LightX2V 4-Step LoRA`（`WanFirstLastFrameToVideo` 首尾帧锁定 + `WanImageToVideo` 悬空拖拽）
- **后处理**：HSV 绿幕抠像 + 去绿边（Despill）+ 统一站立比例与地面线归一化（2160×1215）+ 逐帧分位数时序稳色消除切帧闪烁 + 640×360 VP9-Alpha（CRF 26, 24fps）转码
