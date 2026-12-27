# 项目任务清单

**M1「萧家后山修炼」制作中。** 用户已确认[验收单](../qa/M1_ACCEPTANCE.md)，本轮以同版可试玩交付为目标。派单和交接遵循[协作约定](../../AGENTS.md)，评审顺序见[路线](ROADMAP.md#后山修炼交付条件)。

## 当前工作

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| PM-28 | P0 | 制作人 | 进行中 | 以 `eb4c084` 为起点组织 M1 生产、阶段验收和版本管理。汇总至 `Handoff/M1/README.md`，由制作人独占。 | `62307ad` 起划分交付目录。专业岗按 [M1 验收单](../qa/M1_ACCEPTANCE.md)同版复验，制作人汇总 19 项，用户决定最终体验 |
| PM-26 | P0 | 制作人 | 已完成 | 汇总第一关 1-3 后山修炼的阶段条件、交付证据及用户终验 | [M1 验收单与 Persistent 启动指令](../qa/M1_ACCEPTANCE.md)。用户已确认标准，结果另验 |
| PM-25 | P0 | 制作人 | 已完成 | 明确制作人对话接手顺序及监督责任 | 制作人按[配置](../../.codex/agents/producer.toml)监督和放行，已通过八个原专业对话按岗接手。主对话只处理排期、验收与版本协调 |
| PM-23 | P0 | 制作人 | 已完成 | 从 `4fe20e0` 整理九个岗位、八项技能、资料入口和验收顺序。原型 `709ebc1` 单独归档 | 本轮八个原专业对话均实读对应岗位配置并使用项目技能，有交接实物。自定义岗位是否自动出现在客户端菜单不在此结论内 |
| PM-27 | P0 | 制作人 | 已完成 | 明确选关、概念审核、验收标准与一次 Persistent 的分界 | [关卡开工](../../AGENTS.md#关卡开工) · [制作人](../../.codex/agents/producer.toml)。[M1 验收标准与一次启动指令](../qa/M1_ACCEPTANCE.md)。用户已确认并启动 |

## 后山制作与交接

已确认青衣 v01 与「月下独练」C 稿。首批基线 `eb4c084`，各岗在 `Saved/W/<任务编号>/` 独立工作，按[岗位配置](../../AGENTS.md)使用技能。制作人维护本表。专业岗在各自产物旁记录自测、未验与文件释放状态，由制作人据此更新。二进制单写，原型 `709ebc1` 只作对照或逐项核准复用。

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| GD-08 | P0 | 主策划 | 待验收 | 维护 `docs/design/GD-06.md`，核对 [GD-06](../design/GD-06.md) 与战斗总规，明确教学、跳跃、空中操作与各向闪避的判据，给出木靶活动范围和场地净空 | 首轮规格 `47ebe78` 已合入。动作、客户端按文中时钟与临界样本对接。拳距和后闪据实机择定，主策划组织复测，制作人验收 |
| ART-27 | P0 | 主美 | 已完成 | 按[青衣确认稿](../art/ART-17.md)补前置四图与头发结构，按[月下独练](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)补机位、木靶和布局 | [青衣](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/README.md) `65a8a89`、[后山](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md) `03116a6` 与[材质](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/Materials/README.md) `549fcca` 交接。主美独占 `Handoff/M1/Art/`，留同机位图和视觉复核 |
| ART-28 | P0 | 角色美术 | 待验收 | 用 [MagicLomix](../../.agents/skills/magiclomix-modeling/SKILL.md) 按全身比例验证青衣头部或发型的一件小样 | [原件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/README.md) `c078a44` 已用 1/1。[第二版](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/Edit02/README.md) `fbd4881` 眼部复查可装配。高领与连续形变交 ART-29、TA-10 和主美验 |
| ART-29 | P0 | 角色美术 | 进行中 | 萧炎 · 少年期 · 青衣全身，按 `65a8a89` Full 四图和 TA-10 比例，用 magiclomix-modeling、create-game-assets 交实际工坊原件、分件粗模、头身装配和同光对照 | `cd00fb1` 起，`Saved/W/ART-29/` 独占 `QingYi/Model/ART29/`。`603bb1d` 工坊原件已验，1/1 已用。主美、TA 同意拆件装配，真实试绑和实机另验。 |
| ENV-03 | P0 | 场景美术 | 进行中 | 以 [Genesis 原生场景](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.md) `1e82f7a` 为源，按 age-genesis 和 create-game-assets 交空间修整、独立夜景和活动木靶。 | `801641f` [独立关和木靶](../../Handoff/ENV03/UE01/README.md)初验。`58b1147` [实拍](../../Handoff/ENV03/UE01/RHI.md)转身缺山，返修。独占 SourceArt 与 Content/Doupo 下 `Environments/XiaoFamily/HillCourt/Moonlit/`、`Tools/Environment/ENV03/` 和 `Handoff/ENV03/`。交主美、TA、客户端 |
| CL-12 | P0 | 客户端 | 进行中 | 主工程后山独立入口、输入、跳跃、闪避、教学、镜头、特效接口、HUD 和实机自测 | `cfe666b` 首包实测，返修入口按键与误操作纠错。独占 Source/Doupo、Config、Tools/Training、玩法地图、UI/Training、Audio/HillCourt 和 `Handoff/M1/UE/`。实物齐后同版重验 |
| TA-10 | P0 | TA | 进行中 | 试绑、导入、骨架与动作接口。写 Tools/TechArt/TA10 及角色 Rig/TA10 | `e63ec4b` 头身来源与关节，`2057b59` 成对后闪技术回读。新头退修，真实身体待接。独占 `Content/Doupo/Characters/XiaoYan/Teen/QingYi/`，动作和客户端复核 |
| ANIM-03 | P0 | 动作设计 | 进行中 | 在角色 Animation/ANIM03 开发独立后闪、跳跃和空中动作，复核跑停、三拳与双招 | `d0610ba` [30 条取段表](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/take.json)接 TA，后闪与回架成对取 C2。另测短打，实物复验接触、近地擦脚、撞停和接掌 |
| VFX-03 | P0 | 特效设计 | 进行中 | 斗气、三拳、牵引、爆发、中断与清理。独占 Content/Doupo/FX、Handoff/VFX03 | `3e0d5fe` 已交 6 套特效与 8 项材质，[首测](../../Handoff/VFX03/CL12-b2cbbe3.md)第三拳遮挡、脚尘与近身收束待修。交主美和客户端复核 |
| PM-24 | P0 | 制作人 | 进行中 | 汇总两份小样实际耗时、额度、返修与复现结果，裁定各自是否具备继续生产条件 | 工坊头部和全身源、Genesis 原生场景均已通过本轮来源与下游重开复核。已续派拆件及独立地图，精修前后、实际采用及实机引用待补齐。 |
| QA-02 | P0 | 主策划 / QA | 进行中 | 主策划独立复核 19 项，查同版、缺项、错判与 C2 连续性。独占 `Tools/QA/M1/`、本岗 `Saved/QA02/`、`Handoff/M1/QA/` | `015520a` 复核六态复位、同轮闪避、固定步长四局与真桩边界。按 game-feel 和 camera-systems 续查实时录制、正式结构及同版结果 |

<details>
<summary>后续章节与共享能力储备（未派单）</summary>

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| CL-03 | P1 | 客户端 | 待开始 | 完成格挡、跳跃、双资源、斗技、灼烧、引爆和战斗 HUD | 沿用主工程规则，跳跃先在第一关验证，复核 [技能规格](../design/SKILLS.md) |
| CL-04 | P1 | 客户端 | 待开始 | 完成两阶段狮王、预警、破韧与极限闪避反馈 | 接 CL-03，覆盖 [招式与转阶段](../design/BOSS/AMETHYST_LION.md) |
| CL-05 | P1 | 客户端 | 待开始 | 串联祭坛、山道、Boss 战、炼化、重生和整局重开 | 接 CL-04，复核 [关卡事件](../design/LEVELS/MOUNTAIN_TRIAL.md) |
| QA-01 | P1 | QA / 主策划 | 待开始 | 完整试玩并记录连续三局战斗时长、异火循环、招式可读性与尺度 | 接 CL-05，填写 [验收清单](../qa/ACCEPTANCE_LIST.md) |
| GD-04 | P1 | 主策划 | 待开始 | 依据试玩反馈调整战斗数值和尺寸并记录复测结论 | 接 QA-01，回写 [数值配置](../../data/combat_params.json) 和对应规格 |
| ART-03 | P1 | 美术 | 待开始 | 设计魔兽山脉历练装、玄重尺与背带，标明通用和替换部件 | 开工前评估新绑定，不复用白衣模型 |
| ART-04 | P1 | 美术 | 待开始 | 提供紫晶翼狮王常态和狂化轮廓、攻击朝向及动作参考 | 对照 [Boss 规格](../design/BOSS/AMETHYST_LION.md) |
| ART-05 | P1 | 美术 | 待开始 | 设计祭坛至平台的场景分区、地标和战斗视野 | 依据 [场景需求](../art/ENVIRONMENTS/MOUNTAIN_TRIAL.md) |
| TA-03 | P1 | TA | 待开始 | 验证持尺与背负挂点、越肩遮挡和动作关键帧 | 接 ART-03 及正式绑定，交付挂点说明与动作时序 |
| ART-06 | P2 | 美术 | 待开始 | 整理药老、黑色古戒、纳兰嫣然等开篇人物与道具需求 | 结合 [章节规划](../narrative/WORLDBUILDING.md) 核对出场与造型 |
| NAR-01 | P2 | 剧情 / 主策划 | 待开始 | 拆分乌坦城退婚、拜师、成人礼的互动、教学和演出 | 交付第 1 关流程与对白需求 |
| GD-05 | P2 | 主策划 | 待开始 | 明确第 1 关教学到第 2 关的能力继承，再细化第 3 关双火机制 | 见 [角色成长](../design/CHARACTER_GROWTH.md) |

</details>

## 登记与追溯

- 状态依次使用待开始、进行中、待验收、已完成。受阻时注明阻塞步骤和下一步。P0 为当前阶段，P1 为后续衔接，P2 为储备。未派单的 P0 也不能直接开工。
- [主干历史任务](../archive/BASELINE.md)保留原有待验收、受阻和已完成状态。历史待验项按需重新派单，不能默认为通过。后续需要再次核查的有工具结算归属、正式骨架兼容、脚本桥接与打包。
- [原型任务快照](https://github.com/Joemzl/Doupo/blob/709ebc151cd4c23802a60c19d519d3f07043245a/docs/project/TASKS.md)保留 PM-13 至 PM-22、GD-07、ART-25/26、ENV-02、TA-09、ANIM-02、VFX-02 和 CL-11。新编号沿用各岗位全项目最大值递增，不复用历史编号。
