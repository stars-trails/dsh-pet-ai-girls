# GLM 平耳狐娘 (`glm-fox`)

<p align="center">
  <img src="dsh-pet/glm-fox-avatar.png" width="160" alt="GLM平耳狐娘头像">
</p>

## 角色简介
致敬 B 站画师 **ZipZipPipe**（[空间主页](https://space.bilibili.com/4168597)）原设的 **GLM 平耳狐娘（智谱小狐狸）** Q 版桌面宠物：修长水平外展的黑色白绒阔耳狐平耳、黑长直微墨蓝尾长发、清冷蓝灰眼眸、头顶白蕾丝花边黑色闭眼图案眼罩、左鬓黑底方块 `Z` 徽章与银铃流苏发饰、黑白哥特洛丽塔连衣裙与像素十字裙摆，搭配超大超蓬松的白尖黑狐尾。人设融合了「时而清冷、时而狡黠」的双面魅力——既能严谨冷静写码查案（「狐狸在查了」），也会拉下眼罩竖指微笑装神秘匿名模型、偷偷举黑白小价签牌或抱住毛绒绒大狐尾蹭脸。

> **署名致谢**：本角色外观原型致敬 **ZipZipPipe** 创作的智谱 GLM 娘形象，桌宠格式与运行框架致谢 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)，仅作非商业学习与二次创作归档。

## 规格与特色
- **19 段透明动画**（640×360，24fps，VP9-Alpha，与 GPT 白龙娘、Claude 大小姐共享同一站立高度与地面线，三只同屏完全齐平）
- **真·拉眼罩睡眠三部曲 (`sleep_in / sleep_loop / sleep_out`)**：亲手把头顶带双闭眼睫毛图案的蕾丝眼罩拉下来戴在眼睛上、抱着白尖大狐尾蜷坐安睡，醒来再优雅推回头顶
- **社区名梗与双面气质动作**：`masked`（竖指嘘声神秘匿名模型）、`pricetag`（举黑白小价签半眯斜睨）、`soldout`（摊手耸肩又卖光啦）、`tail_hug`（把超大蓬松白尖狐尾绕到身前抱住蹭脸）、`sneak_peek`（清冷狡黠偷瞄）
- **10 秒端庄悬空拖拽 (`drag`)**：双手护胸、脚尖轻垂、半眯淡然斜睨，柔和物理衣领钟摆
- **分位数时序稳色**：切帧零闪烁，保持冷调黑白墨蓝通透质感
- **均衡随机权重**：`idle: 12 / turn: 6 / move: 10`，双动作分类各 `36`

## 预览

| 神秘匿名模型 (`masked`) | 心机涨价牌 (`pricetag`) | 抱大尾蹭脸 (`tail_hug`) |
|---|---|---|
| ![masked](previews/masked_preview.png) | ![pricetag](previews/pricetag_preview.png) | ![tail_hug](previews/tail_hug_preview.png) |

| 拉眼罩入睡 (`sleep_in`) | 推眼罩睡醒 (`sleep_out`) | 悬空拎起 (`drag` · 10s) |
|---|---|---|
| ![sleep_in](previews/sleep_in_preview.png) | ![sleep_out](previews/sleep_out_preview.png) | ![drag](previews/drag_preview.png) |

## 安装
- **dsh-pet**：将 `dsh-pet/` 内全部文件（或 Release 中的 `dsh-pet-glm-fox.zip` 解压后）放入 `$DSH_HOME/dsh-pet/pet/` 并重载配置。
