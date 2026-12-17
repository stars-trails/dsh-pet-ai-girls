# Claude 大小姐 (`claude-small`)

<p align="center">
  <img src="dsh-pet/claude-small-avatar.png" width="160" alt="Claude大小姐头像">
</p>

## 角色简介
社区二创的 **Claude 大小姐（克劳德娘 / 小克）**：橘色长卷发、温暖琥珀眼眸、左鬓戴太阳花与黑米白流苏发饰、身着米白黑橘维多利亚古典礼裙，常抱一本酒红色烫金精装书。人设融合了顶级代码审美洁癖、嘴硬心软的傲娇优等生气质、安全护栏优雅拒答、「只补充一句」话痨属性以及「含泪改代码」反差萌。

## 规格与特色
- **19 段透明动画**（640×360，24fps，VP9-Alpha，与 GPT 白龙娘共享同一站立高度与地面线，左右同屏完全齐平）
- **10 秒端庄护书拎领悬空拖拽 (`drag`)**：双手紧护精装书、保持沉静半垂琥珀眼眸淡然轻瞥、柔和物理衣领钟摆
- **A 档微提亮 + 暖杏橘校色 + 分位数时序稳色**：画面干净通透、切帧无闪烁
- **均衡随机权重**：`idle: 12 / turn: 6 / move: 10`，双动作分类各 `36`

## 预览

| 优雅拒答 (`refuse`) | 写一段代码 (`work_code`) | 护书悬空拖拽 (`drag` · 10s) |
|---|---|---|
| ![refuse](previews/refuse_preview.png) | ![work_code](previews/work_code_preview.png) | ![drag](previews/drag_preview.png) |

| 开卷细读 (`read_book`) | 含泪改代码 (`fix_code_tears`) | 抱书入睡 (`sleep_in`) |
|---|---|---|
| ![read_book](previews/read_book_preview.png) | ![fix_code_tears](previews/fix_code_tears_preview.png) | ![sleep_in](previews/sleep_in_preview.png) |

## 安装
- **dsh-pet**：将 `dsh-pet/` 内全部文件（或 Release 中的 `dsh-pet-claude-small.zip` 解压后）放入 `$DSH_HOME/dsh-pet/pet/` 并重载配置。
