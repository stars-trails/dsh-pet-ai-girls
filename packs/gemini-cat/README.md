# Gemini 哈基米猫娘 (`gemini-cat`)

<p align="center">
  <img src="dsh-pet/gemini-cat-avatar.png" width="160" alt="Gemini哈基米猫娘头像">
</p>

## 角色简介
致敬 B 站画师 **ZipZipPipe**（[空间主页](https://space.bilibili.com/4168597)）原设的 **Gemini 哈基米猫娘（小基米）** Q 版桌面宠物：蓝紫渐变粉紫超长卷发、头顶俏皮呆毛与双侧小丸子头、粉白内绒蓝紫猫耳、标志性**左粉红右琥珀金异色瞳**、左侧大号幻彩金边四芒星发饰、深靛蓝金边星辰露脐上衣与宽袖外披、白蕾丝衬裙短裙、右腿星辰腿环、白色泡泡堆堆袜与虹彩厚底鞋，以及蓬松的蓝紫粉渐变大猫尾。人设融合了「反重力（Antigravity）漂浮」「Nano Banana 香蕉画笔」「哈气炸毛」「百万上下文压缩」「双子座双方案思考」与软萌呼噜摇尾等社区经典名梗。

> **署名致谢**：本角色外观原型致敬 **ZipZipPipe** 创作的 Gemini 娘形象，桌宠格式与运行框架致谢 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)，仅作非商业学习与二次创作归档。

## 规格与特色
- **19 段透明动画**（640×360，24fps，VP9-Alpha，与 GPT 白龙娘、Claude 大小姐、GLM 平耳狐娘共享同一站立高度与地面线，四只同屏完全齐平）
- **社区名梗专属动作**：`antigravity`（反重力原地失重浮空撒星芒）、`nano_banana`（举香蕉画笔挥蓝紫星光）、`hiss`（小猫爪傲娇哈气）、`pat_purr`（眯眼呼噜摇尾）、`stretch`（猫猫大伸懒腰）、`sulk`（抱臂鼓腮傲娇）
- **抱大猫尾睡眠三部曲 (`sleep_in / sleep_loop / sleep_out`)**：蜷坐抱紧蓝紫粉大猫尾呼噜安睡，醒来眨异色瞳轻盈起身
- **10 秒端庄悬空拖拽 (`drag`)**：双手乖巧收在胸前、脚尖轻垂、飞机耳轻压、柔和物理衣领钟摆
- **分位数时序稳色**：切帧零闪烁，保持梦幻蓝紫粉金高通透质感
- **均衡随机权重**：`idle: 12 / turn: 6 / move: 10`，双动作分类各 `36`

## 预览

| 反重力漂浮 (`antigravity`) | 傲娇哈气 (`hiss`) | 眯眼呼噜 (`pat_purr`) |
|---|---|---|
| ![antigravity](previews/antigravity_preview.png) | ![hiss](previews/hiss_preview.png) | ![pat_purr](previews/pat_purr_preview.png) |

| 猫猫大伸懒腰 (`stretch`) | 抱尾入睡 (`sleep_in`) | 悬空拎起 (`drag` · 10s) |
|---|---|---|
| ![stretch](previews/stretch_preview.png) | ![sleep_in](previews/sleep_in_preview.png) | ![drag](previews/drag_preview.png) |

## 安装
- **dsh-pet**：将 `dsh-pet/` 内全部文件（或 Release 中的 `dsh-pet-gemini-cat.zip` 解压后）放入 `$DSH_HOME/dsh-pet/pet/` 并重载配置。
