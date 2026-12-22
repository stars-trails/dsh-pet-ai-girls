# Kimi 娘 · 月影长笛少女 (`kimi-moon`)

<p align="center">
  <img src="dsh-pet/kimi-moon-avatar.png" width="160" alt="Kimi娘头像">
</p>

## 角色简介
致敬 B 站画师 **ZipZipPipe（胖次狐）**（[空间主页](https://space.bilibili.com/4168597)）原设的 **Kimi 娘（月之暗面 Moonshot）** Q 版桌面宠物：统一 2.05 头身姐妹比例、清冷沉静的月光银紫蓝双眸与微抿淡然小嘴、银白渐浅冰蓝超长飘逸波浪长发、白色蕾丝花边女仆头带、左侧标志性**银色弯月黑三棱镜彩虹光束发饰与藏青 K 字音符蝴蝶结**、拂风飘逸的深藏青星空乐谱披肩、白褶灯笼袖衬衫与藏青银链马甲、斜裁非对称前短后长半透明星纱外裙（配起伏黑白琴键内边与彩虹棱镜内衬）、银色高音谱号与 K 字徽章腰链、腰挂银色长笛、白丝连裤袜与藏青玛丽珍鞋。人设融合了「**《无声月面》闭目横吹银笛（`flute_play` · 8.12s 拼接特写）**」「三棱镜彩虹折射」「200 万字无损长上下文速读」「K2.5 Agent 集群指挥」「全网月相检索」「月夜提裙礼」与清冷小别扭等社区经典名梗。

> **署名致谢**：本角色外观原型致敬 **ZipZipPipe（胖次狐）** 创作的 Kimi 娘（Entry 06）形象，桌宠格式与运行框架致谢 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)，仅作非商业学习与二次创作归档。

## 规格与特色
- **20 段透明动画**（640×360，24fps，VP9-Alpha，与 GPT 白龙娘、Claude 大小姐、GLM 平耳狐娘、Gemini 哈基米猫娘共享同一站立高度与地面线 `329–331 px`，五姐妹同屏完全齐平）
- **专属彩蛋 · 闭目横吹银笛 (`flute_play` · 8.12s)**：两段 65f 拼接（`flute_in` + `flute_out`，195 帧无重复中帧），从容执起银色长笛闭目吹奏《无声月面》，银色月光音符星尘随风流淌后优雅收笛归位；任务顺利完成（`workStatus[4]`）、电量/额度充沛或点击互动均可触发
- **社区名梗专属动作**：`prism_beam`（三棱镜彩虹光谱折射）、`long_context`（200 万字发光星卷速读）、`agent_swarm`（K2.5 Agent 集群星轨指挥）、`web_search`（银白月相星盘联网检索）、`curtsy`（月夜女仆提裙礼）、`sulk`（清冷拢臂小别扭）、`bonk`（护发饰轻嗔）
- **蜷坐安眠三部曲 (`sleep_in / sleep_loop / sleep_out`)**：闭目轻叠双手于膝前、星空琴键裙摆柔顺铺展，醒来轻眨月光银紫瞳优雅起身
- **10 秒清冷悬空拖拽 (`drag`)**：双手端庄交叠于藏青马甲胸前、脚尖并拢轻垂、柔和物理衣领钟摆，全程高冷不慌乱
- **分位数时序稳色**：逐帧锁定首帧前景分布，保持清冷银白与深藏青星夜高通透质感
- **均衡随机权重**：`idle: 12 / turn: 6 / move: 10`，双动作分类各 `36`（总计严格 `100`，零死锁）

## 预览

| 闭目吹笛 (`flute_play` · 8.12s) | 三棱镜折射 (`prism_beam`) | 200万字速读 (`long_context`) |
|---|---|---|
| ![flute_play](previews/flute_play_preview.png) | ![prism_beam](previews/prism_beam_preview.png) | ![long_context](previews/long_context_preview.png) |

| Agent集群指挥 (`agent_swarm`) | 蜷坐入睡 (`sleep_in`) | 悬空拎起 (`drag` · 10s) |
|---|---|---|
| ![agent_swarm](previews/agent_swarm_preview.png) | ![sleep_in](previews/sleep_in_preview.png) | ![drag](previews/drag_preview.png) |

## 安装
- **dsh-pet**：将 `dsh-pet/` 内全部文件（或 Release 中的 `dsh-pet-kimi-moon.zip` 解压后）放入 `$DSH_HOME/dsh-pet/pet/` 并重载配置。
