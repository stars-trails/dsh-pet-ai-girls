# GPT 白龙娘 (`gpt-dragon`)

<p align="center">
  <img src="dsh-pet/gpt-dragon-avatar.png" width="160" alt="GPT白龙娘头像">
</p>

## 角色简介
社区二创的 **GPT 白龙娘（远古白龙前辈）**：银白长卷发、紫水晶眼眸、白紫小龙角、薄龙翼与鳞尾，身着白紫礼裙。气质清冷高雅又带点豪门大小姐的傲娇与巨龙囤金币反差萌，口头禅是把用户的脑洞和烦恼「稳稳接住」。

## 规格与特色
- **19 段透明动画**（640×360，24fps，VP9-Alpha，2160×1215 统一站立比例与地面线）
- **10 秒清冷仙子拎领悬空拖拽 (`drag`)**：半垂紫眸微嗔轻瞥、双手轻拢广袖、柔和物理衣领钟摆
- **逐帧分位数时序稳色**：消除切换动作时的亮度闪烁
- **均衡随机权重**：`idle: 12 / turn: 6 / move: 10`，双动作分类各 `36`
- **附带 Codex 桌面端 Pets v2 精灵图包**（`codex-pet/`，`1536×2288` 极缓呼吸版）

## 预览

| 稳稳接住 (`catch`) | 囤金币 (`hoard_gold`) | 清冷悬空拖拽 (`drag` · 10s) |
|---|---|---|
| ![catch](previews/catch_preview.png) | ![hoard_gold](previews/hoard_gold_preview.png) | ![drag](previews/drag_preview.png) |

| 一本正经胡说 (`hallucinate`) | 算力过载瘫坐 (`overload_slump`) | 抱尾入睡 (`sleep_in`) |
|---|---|---|
| ![hallucinate](previews/hallucinate_preview.png) | ![overload_slump](previews/overload_slump_preview.png) | ![sleep_in](previews/sleep_in_preview.png) |

## 安装
- **dsh-pet**：将 `dsh-pet/` 内全部文件（或 Release 中的 `dsh-pet-gpt-dragon.zip` 解压后）放入 `$DSH_HOME/dsh-pet/pet/` 并重载配置。
- **Codex 桌面端**：将 `codex-pet/` 内文件放入 `~/.codex/pets/gpt-dragon/`，重启 Codex 并在 `Settings → Appearance → Pets` 启用。
