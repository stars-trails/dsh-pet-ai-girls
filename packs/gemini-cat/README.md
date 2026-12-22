# Gemini 哈基米猫娘 (`gemini-cat`)

<p align="center">
  <img src="dsh-pet/gemini-cat-avatar.png" width="160" alt="Gemini哈基米猫娘头像">
</p>

## 角色简介
致敬 B 站画师 **ZipZipPipe**（[空间主页](https://space.bilibili.com/4168597)）原设的 **Gemini 哈基米猫娘（小基米）** Q 版桌面宠物：2.05 头身姐妹统一比例、蓝紫渐变粉紫超长卷发、头顶俏皮呆毛与双侧小丸子头、粉白内绒蓝紫猫耳、标志性**左粉红右琥珀金异色瞳**、左侧大号幻彩金边四芒星发饰、深靛蓝金边四层露脐星辰上衣（胸口白底幻彩四芒星与轻露小腰）、轻盈飘逸的深蓝紫金边长款星辰广袖、深蓝星辰百褶短裙与白蕾丝衬裙、右腿星辰腿环、白色堆堆袜与虹彩厚底鞋，以及蓬松的蓝紫粉渐变大猫尾。人设融合了「**棘背龙形态觉醒（`spinosaurus`）**」「反重力（Antigravity）漂浮」「Nano Banana 香蕉画笔」「哈气炸毛」「百万上下文压缩」「双子座双方案思考」与软萌呼噜摇尾等社区经典名梗。

> **署名致谢**：本角色外观原型致敬 **ZipZipPipe** 创作的 Gemini 娘形象，桌宠格式与运行框架致谢 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)，仅作非商业学习与二次创作归档。

## 规格与特色
- **20 段透明动画**（640×360，24fps，VP9-Alpha，与 GPT 白龙娘、Claude 大小姐、GLM 平耳狐娘共享同一站立高度与地面线，四只同屏完全齐平）
- **新增彩蛋 · 猫猫棘背龙形态 (`spinosaurus` · 8.1s)**：受惊应激瞬间侧身踮脚高高弓腰、锯齿呆毛、飞机耳压平、巨型鸡毛掸子炸毛尾与露小虎牙哈气，随后羞涩顺毛复原；在 **任务报错 (`workStatus[5]`) / 额度告急 (`balance[5]`) / 撞击碰撞 (`collision` & `impacts`)** 时自动触发，也可通过点击或右键菜单随机触发
- **社区名梗专属动作**：`spinosaurus`（棘背龙形态觉醒）、`antigravity`（反重力原地失重浮空撒星芒）、`nano_banana`（举香蕉画笔挥蓝紫星光）、`hiss`（小猫爪傲娇哈气）、`pat_purr`（眯眼呼噜摇尾）、`stretch`（猫猫大伸懒腰）、`sulk`（抱臂鼓腮傲娇）
- **抱大猫尾睡眠三部曲 (`sleep_in / sleep_loop / sleep_out`)**：蜷坐抱紧蓝紫粉大猫尾呼噜安睡，醒来眨异色瞳轻盈起身
- **10 秒端庄悬空拖拽 (`drag`)**：双手乖巧收在胸前、脚尖轻垂、飞机耳轻压、柔和物理衣领钟摆
- **分位数时序稳色**：切帧零闪烁，保持梦幻蓝紫粉金高通透质感
- **均衡随机权重**：`idle: 12 / turn: 6 / move: 10`，双动作分类各 `36`

## 预览

| 棘背龙形态 (`spinosaurus`) | 反重力漂浮 (`antigravity`) | 傲娇哈气 (`hiss`) |
|---|---|---|
| ![spinosaurus](previews/spinosaurus_preview.png) | ![antigravity](previews/antigravity_preview.png) | ![hiss](previews/hiss_preview.png) |

| 香蕉画笔 (`nano_banana`) | 抱尾入睡 (`sleep_in`) | 悬空拎起 (`drag` · 10s) |
|---|---|---|
| ![nano_banana](previews/nano_banana_preview.png) | ![sleep_in](previews/sleep_in_preview.png) | ![drag](previews/drag_preview.png) |

## 安装
- **dsh-pet**：将 `dsh-pet/` 内全部文件（或 Release 中的 `dsh-pet-gemini-cat.zip` 解压后）放入 `$DSH_HOME/dsh-pet/pet/` 并重载配置。
