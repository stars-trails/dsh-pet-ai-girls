# dsh-pet-ai-girls 🐾✨

面向 [dsh-pet](https://github.com/PC2005-cloud/dsh-pet)（以及 OpenAI Codex 桌面端 Pets）的 **AI 娘宇宙桌面宠物角色包合集**。每种 AI 娘独立分包管理、严格遵循 `dsh-pet` 原生导入规范，开箱即用、便于持续扩展新角色。

> **二次创作致谢**：本仓库所有角色包均为基于 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet) 制作与归档的自定义桌宠，遵循原作者的二次创作署名约定。

<p align="center">
  <a href="packs/gpt-dragon/"><img src="packs/gpt-dragon/dsh-pet/gpt-dragon-avatar.png" width="150" alt="GPT白龙娘"></a>
  &nbsp;&nbsp;
  <a href="packs/claude-small/"><img src="packs/claude-small/dsh-pet/claude-small-avatar.png" width="150" alt="Claude大小姐"></a>
  &nbsp;&nbsp;
  <a href="packs/glm-fox/"><img src="packs/glm-fox/dsh-pet/glm-fox-avatar.png" width="150" alt="GLM平耳狐娘"></a>
  &nbsp;&nbsp;
  <a href="packs/gemini-cat/"><img src="packs/gemini-cat/dsh-pet/gemini-cat-avatar.png" width="150" alt="Gemini哈基米猫娘"></a>
  &nbsp;&nbsp;
  <a href="packs/kimi-moon/"><img src="packs/kimi-moon/dsh-pet/kimi-moon-avatar.png" width="150" alt="Kimi月影长笛娘"></a>
</p>

---

## 已收录角色包 (`packs/`)

| 角色 | 包 ID | 详情文档 | 规格 | 独立下载包（Releases） |
|---|---|---|---|---|
| **GPT 白龙娘** | `gpt-dragon` | [packs/gpt-dragon](packs/gpt-dragon/README.md) | 19 段稳色透明 WebM · 10s 清冷悬空拖拽 · 含 Codex Pets v2 精灵图 | [dsh-pet-gpt-dragon.zip](https://github.com/stars-trails/dsh-pet-ai-girls/releases/latest) / [codex-pet-gpt-dragon.zip](https://github.com/stars-trails/dsh-pet-ai-girls/releases/latest) |
| **Claude 大小姐** | `claude-small` | [packs/claude-small](packs/claude-small/README.md) | 19 段 A 档校色稳色透明 WebM · 10s 护书悬空拖拽 · 与龙娘同高齐平 | [dsh-pet-claude-small.zip](https://github.com/stars-trails/dsh-pet-ai-girls/releases/latest) |
| **GLM 平耳狐娘** | `glm-fox` | [packs/glm-fox](packs/glm-fox/README.md) | 19 段稳色透明 WebM · 真·拉眼罩抱尾睡眠 · 10s 悬空拖拽 · 致敬 ZipZipPipe 原设 | [dsh-pet-glm-fox.zip](https://github.com/stars-trails/dsh-pet-ai-girls/releases/latest) |
| **Gemini 哈基米猫娘** | `gemini-cat` | [packs/gemini-cat](packs/gemini-cat/README.md) | 20 段稳色透明 WebM · 含棘背龙形态觉醒/反重力/香蕉画笔 · 10s 悬空拖拽 · 致敬 ZipZipPipe 原设 | [dsh-pet-gemini-cat.zip](https://github.com/stars-trails/dsh-pet-ai-girls/releases/latest) |
| **Kimi 月影长笛娘** | `kimi-moon` | [packs/kimi-moon](packs/kimi-moon/README.md) | 20 段稳色透明 WebM · 8.1s 闭目横吹银笛/三棱镜折射/200万字速读/Agent集群 · 10s 清冷悬空拖拽 · 致敬 ZipZipPipe 原设 | [dsh-pet-kimi-moon.zip](https://github.com/stars-trails/dsh-pet-ai-girls/releases/latest) |

*(后续新增 Qwen 千问大小姐、Grok 小恶魔、DeepSeek 等角色时，只需在 `packs/<新角色ID>/` 下按统一结构扩展即可。)*

---

## 快速导入到 `dsh-pet`

### 方式一：直接下载单个角色 `.zip`（最省心）
1. 前往 [Releases](https://github.com/stars-trails/dsh-pet-ai-girls/releases/latest) 下载你想养的角色压缩包（如 `dsh-pet-gpt-dragon.zip`、`dsh-pet-claude-small.zip`、`dsh-pet-glm-fox.zip`、`dsh-pet-gemini-cat.zip` 或 `dsh-pet-kimi-moon.zip`）；
2. 直接解压到 `$DSH_HOME/dsh-pet/pet/`（Windows 默认为 `C:\Users\<用户名>\.dsh\dsh-pet\pet\`）；
3. 重启 DSH，或在已有桌宠右键菜单点击 **「重载配置」** 即可生效。

### 方式二：克隆仓库后一键脚本安装（Windows PowerShell）
```powershell
# 安装指定角色包并自动热重载 DSH
.\scripts\install.ps1 gpt-dragon
.\scripts\install.ps1 claude-small
.\scripts\install.ps1 glm-fox
.\scripts\install.ps1 gemini-cat
.\scripts\install.ps1 kimi-moon

# 一次安装全部角色包（加 -IncludeCodexPet 可同步安装 Codex 桌面端精灵图）
.\scripts\install.ps1 all -IncludeCodexPet
```

---

## 目录结构与扩展规范

```text
├── packs/
│   ├── gpt-dragon/                  # GPT 白龙娘独立包
│   │   ├── README.md                # 本角色说明与动作预览
│   │   ├── dsh-pet/                 # 严格对齐 dsh-pet 导入规范（平铺即可直接复制进 pet/）
│   │   │   ├── gpt-dragon-config.json
│   │   │   ├── gpt-dragon-avatar.png
│   │   │   ├── gpt-dragon-character.png
│   │   │   └── gpt-dragon-animation/*.webm
│   │   ├── codex-pet/               # 可选：Codex 桌面端 Pets v2 精灵图包
│   │   ├── keyframes/               # 站姿 / 睡姿绿幕基准帧
│   │   └── previews/                # 全部动作预览图
│   ├── claude-small/                # Claude 大小姐独立包（同构）
│   │   ├── README.md
│   │   ├── dsh-pet/
│   │   ├── keyframes/
│   │   └── previews/
│   ├── glm-fox/                     # GLM 平耳狐娘独立包（同构）
│   │   ├── README.md
│   │   ├── dsh-pet/
│   │   ├── keyframes/
│   │   └── previews/
│   ├── gemini-cat/                  # Gemini 哈基米猫娘独立包（同构）
│   │   ├── README.md
│   │   ├── dsh-pet/
│   │   ├── keyframes/
│   │   └── previews/
│   └── kimi-moon/                   # Kimi 月影长笛娘独立包（同构）
│       ├── README.md
│       ├── dsh-pet/
│       ├── keyframes/
│       └── previews/
├── archive/                         # 历史早期版本归档（gpt-dragon v1/v2）
└── scripts/
    ├── pack_pets.py                 # 自动校验配置、防死锁检查并输出各角色独立 .zip 到 dist/
    ├── install.ps1                  # Windows 一键导入与热重载脚本
    └── ...                          # ComfyUI Wan2.2 批量生成、绿幕抠像、时序稳色、物理钟摆与 Codex 转换脚本
```

### 校验与重新打包（新增角色时使用）
新增 `packs/<new-id>/dsh-pet/` 后运行：
```bash
python scripts/pack_pets.py
```
脚本会自动校验：
1. 是否符合 `dsh-pet` 的 `<prefix>-config.json` + `<prefix>-animation/*.webm` 命名规范；
2. 配置中引用的所有动画文件是否齐全；
3. `idle` 是否误入 `animations.events`（防止死循环卡死待机）；
4. `animationWeights` 与 `categories` 权重之和是否严格等于 `100`；
5. 自动在 `dist/` 生成各角色的即插即用 `.zip` 压缩包，供上传 GitHub Releases。

---

## 制作流水线说明
所有动画均由本地 **NVIDIA RTX A4000 (16GB VRAM)** 运行开源模型免费生成：
- **模型**：`Wan2.2-I2V-A14B` (`Q4_K_M` GGUF HighNoise + LowNoise) + `LightX2V 4-Step LoRA`（`WanFirstLastFrameToVideo` 首尾帧锁定 + `WanImageToVideo` 悬空拖拽）
- **后处理**：HSV 绿幕抠像 + 去绿边（Despill）+ 统一站立比例与地面线归一化（2160×1215）+ 逐帧分位数时序稳色消除切帧闪烁 + 640×360 VP9-Alpha（CRF 26, 24fps）转码
