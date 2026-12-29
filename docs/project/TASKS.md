# 项目任务清单

**M1「萧家后山修炼」制作中。** 用户已确认[验收单](../qa/M1_ACCEPTANCE.md)，本轮以同版可试玩交付为目标。派单和交接遵循[协作约定](../../AGENTS.md)，评审顺序见[路线](ROADMAP.md#后山修炼交付条件)。

## 当前工作

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| PROP-03 | 试制 | 13 道具美术，03 主美审形 | 已核派 | 第一章跨关，自本地 `main` 的 `84da09b` 建 `feat/ch01/prop-03-xuanzhong-ruler`、`Saved/W/PROP-03/`。独写该树 `SourceArt/Props/PROP03/`、`Tools/Props/PROP03/`、`Handoff/PROP03/`，临时文件限 `Saved/PROP03/`。按主目录 `a29d942` 的[岗位配置](../../.codex/agents/prop-artist.toml)和本单，用本地 Blender、create-game-assets、camera-systems、performance-optimization 做三款原创玄重尺造型小样 | 主美统一投递。按[道具验收](../art/ART_PIPELINE.md#角色与道具概念图)交同尺度横排多视图、尺寸与握位、枢轴、握持和背负比例示意、越肩遮挡预判、可编辑源件及几何与材质统计。主美审形，制作人复核，用户选型。仅示意，未授权角色试装、背带或 UE 验证 |
| ART-47 | 试制 | 03 主美 | 已核派 | `ff19b75` → `docs/ch01-lv01-s03/art-47-motion-review`。用 create-game-assets、camera-systems、ue-rendering-review 对照青衣 v01、ART-30 静态终审和[三版动作样板](#萧炎动作样板交接)，仅写审阅与退修记录 | 主美向以下五岗各派一次，安排一名只读监督。交同版原速横排、问题帧、各版结论和退回责任岗。制作人复核，用户定体验 |
| TA-13 | P0 | 06 技术美术 | 已核派 | TA-12 `8419e33` → `feat/ch01-lv01-s03/ta-13-motion-rig`。独写青衣 `Rig/TA13/`、`Tools/TechArt/TA13/` 及本单导入包。用 Blender、create-game-assets、performance-optimization 制作控制器 | 先交 07 岗可编辑副本、骨映射、约束和导出协议。接回动作后验烘焙往返、纠正形态、手面及 63 段兼容，发布匹配的角色、动作和手面清单给 09 岗，04 岗验形 |
| ANIM-06 | P0 | 07 动作设计 | 已核派 | ANIM-05 `48e51af` → `feat/ch01-lv01-s03/anim-06-motion-sample`。独写青衣 `Animation/ANIM06/`。用 Blender、game-feel、camera-systems 标注授权参考、承重脚与发力帧 | 只用 TA-13 已发布副本，交主动作、距离修正、可编辑关键帧、烘焙动作及接续表给 06 岗。主美审玩家原速和侧视剪影 |
| CL-19 | P0 | 09 客户端 | 已核派 | CL-18 `d56ff7f` → `feat/ch01-lv01-s03/cl-19-motion-comparison`。独写本树 `Source/Doupo/` 中样板接入、位移、采集和回归代码、`Tools/CL19/` 与隔离运行副本。用 unreal-cpp-gameplay、game-feel、camera-systems、performance-optimization | 对照 CL-15 `13c805c` 和原 Combined，先验 A，按 06 岗清单装 B，按 GD-11 结论试 C。交独立入口、事件与碰撞记录、原片及帧耗，02 岗验判定，主美审片 |
| ART-48 | P0 | 04 角色美术 | 已核派 | `ff19b75` → `docs/ch01-lv01-s03/art-48-deformation-review`。仅写验形证据和二期建议。用 blender-character-refinement、create-game-assets 对照青衣 v01、`7b22624` 与同版实物 | 先列 A 姿势基准，复核同网格 B 的下颌、眼颈、肩腋、手型、衣摆、带尾和发梢。问题帧交 06、07 岗及主美。只评估扩骨，不改角色 |
| GD-11 | P0 | 02 主策划 | 已核派 | `ff19b75` → `docs/ch01-lv01-s03/gd-11-motion-rules`。用 game-feel、camera-systems，仅写动作专项规则、用例和复核结论 | 先交 09 岗 C 可试范围及中断已移距离、转向、接招、落地和碰撞预期，复核实测差异。不得改 GD-09、剧情、数值、后山放行条件或实装参数 |
| ART-46 / PROP-02 | 试制 | 13 岗道具美术，主美审形 | 三维初审通过 | 第一关 `71db52c` → `feat/ch01-lv01/prop-02-rings` 的 `52d11f4`。13 岗已释放 `Saved/W/PROP-02/` 下的 `SourceArt/Props/PROP02/`、`Tools/Props/PROP02/` 和 `Handoff/PROP02/`。使用本地 Blender、create-game-assets、performance-optimization、ue-rendering-review | 按[道具交接](../art/ART_PIPELINE.md#角色与道具概念图)复核萧炎古戒和三款初级纳戒的横排多视图、静态指模和 64 px 缩略图。四件初样通过主美审形，交用户审阅。未验角色手型和动作，未替换青衣挂件，未合入 UE |
| NAR-01 | P0 | 16 剧情策划 | 已核派 | 第一关 `3a8ed5e` 后的本单登记提交 → `docs/ch01-lv01/nar-01-wutan-script`、`Saved/W/NAR-01/`。仅写 `docs/narrative/CH01/WUTAN.md`。按 game-feel、camera-systems 交 1-1 退婚、1-2 拜师授技、1-3 修炼过渡、1-4 成人礼逐场审阅稿 | 每场列人物动机、对白、演出、交还控制、分支、跳过与读档、资产需求。完成后由剧情策划在正式对话直接通知用户审核，附入口、版本及待定项，同时交 02 岗复核 |
| BAL-01 | P0 | 15 数值策划 | 已核派 | 续 `fa7617a`，独写 `CH01/Balance/`，按 game-feel 与 GD-09 的纳戒要求给出品阶容量、药品丹药、奖励来源与消耗候选。覆盖六关 18 节，列期初、获取、使用、结存及可复算样例 | 对照不用药基线，验满包领奖、换低容量戒、耗药后重试、读档和防重复领取。交 02 岗复算，实装参数只读 |
| GD-09 | P0 | 02 主策划 | 进行中 | 续 `568bd06` [第一章总案](#第一章策划交接)，仅写 `CH01/README.md`。按 game-feel、camera-systems 提交 1-3 情境引导、按键呈现与赴礼衔接待审方案 | 负责向 16、15 岗转派。按实际提交复核剧本、关卡、奖励与存读档一致性，区分既定规则、候选和未验项，统一反馈用户 |
| LD-01 | P0 | 14 关卡策划 | 待验收 | `a7be33b` 的 `CH01/Levels/` 为地图与恢复点依据，本轮只读 | 需要时协助 02 岗核节点、可达和失败恢复，不另建树、不改稿 |
| GD-10 | P0 | 02 主策划 | 待验收 | 第一关 `f615277` → `docs/ch01-lv01/gd-10-practice-acceptance`、`Saved/W/GD-10/`。路线、M1 验收单及 GD-06 修订稿 `f93f552` 已交 | 本轮只读。沿用自由修炼与内部五步回归分离的口径，未定条件不作放行要求 |
| ART-43 | 概念 | 主美 | 设计已合入 | `0d22594` → `feat/ch01-lv01-s03/art-43-hud-concept`，独立树 `Saved/W/ART-43/`。按[战斗界面与教学调整](DECISIONS.md)、camera-systems、game-feel、imagegen 设计 | 第一关 `f615277` 仅接收 `eebacb0` 的[确认图](../../SourceArt/UI/ART43/HUD-02.png)与提示词。按[四向槽与背包约定](../art/ART_DIRECTION.md#战斗界面与背包)补充交互。未接入 UE，未改原试玩 |
| ART-45 | 维护 | 主美与资产库维护子 Agent | 本地已更新 | 一名子 Agent 更新本机 `美术资产库/`，核对 ART-43、ART-42、CL-18、ART-44 与 PROP-01 既有交付。桌面入口不变，本地库不入 Git | 四个界面条目、七件道具初样已收录。HUD 可并排对照，启动页标明独立实拍，地图仍为提案。离线复测两版动作和场景、收藏批注及导入导出通过。回收任务树前按库内说明迁移引用 |
| ART-44 | 概念 | 主美 | 往返交互待审 | `0d22594` → `feat/ch01-lv01/art-44-map-concepts`，独立树 `Saved/W/ART-44/`。沿用双层图 `526c996`，参照 LD-01 `95b4b42` 的乌坦城选中与定位规则 | `0cce5db` 的 `SourceArt/UI/ART44/MapFlow.html`。本地还需相邻 ART-43 的 HUD-02。乌坦城与萧家后山逐层往返，键位为提案，未派实装 |
| ART-42 | 概念 | 主美 | 用户确认 | 第一关 `c798a5f` → `feat/ch01-lv01/art-42-title-concept`，`Saved/W/ART-42/`。主美用 imagegen 参考青衣 v01、ART-31 远眺稿设计启动主界面 | 前期使用 `8ecb21e` 的 `SourceArt/UI/ART42/Title-01.png`，原稿只读，后续随关卡迭代。四类已否决界面不在此范围 |
| UX-02 | 制作 | 11 岗设计，主美审图，09 岗协调 12 岗实装 | 独立集成复测 | 11 岗从 ART-42 `8ecb21e` 新建 `feat/ch01-lv01/ux-02-title`、`Saved/W/UX-02/`，独写 `SourceArt/UI/UX02/`、`Handoff/UX02/`。按 create-game-assets、game-feel、camera-systems、ue-rendering-review 交前期启动页分层美术、交互状态、适配标注及横向对照 | 11 岗分层件 `c68bd4a`，12 岗 UIE-02 资源复用修订 `dc43b9b`。09 岗 CL-18 和 12 岗从 CL-17 `8d0318e` 独立开发，接口见 `1dd68e8`。主美已看有档与焦点切换实拍，等完整复测。暂不接新开局，不替换旧试玩入口 |
| ART-41 / PROP-01 | 试制 | 主美监督、13 岗道具美术执行 | 三维初审通过 | 第一关 `5ebe75c` → `feat/ch01-lv01/prop-01-scroll-medicine`，`Saved/W/PROP-01/`。13 岗已释放本树 `SourceArt/Props/PROP01/`、`Tools/Props/PROP01/` 和 `Handoff/PROP01/`。按 create-game-assets、ue-rendering-review、performance-optimization 核对四阶通用卷轴、普通及高级药瓶和一颗丹药 | 主美已核对[分支和依赖](../art/ART_PIPELINE.md#美术资产分支与依赖)。`a9c3e70` 七件初版造型通过，不返修。审阅入口为本树 `Handoff/PROP01/index.html`。未验持握、游戏网格或 UE 性能，未合入 |
| ART-39 | P0 | 主美 | 已派发 | 第一关 `e43fe83`，按 ue-rendering-review、camera-systems 和 create-game-assets 复审[树林样板](#art-39-树林样板)，调度渲染 TA，独占 `Saved/Handoff/ART39/` 的审阅材料 | 对照 ART-31 五图、用户红框与同版玩家视角，交制作人核对证据，用户确认样板后再推广 |
| ENV-07 | P0 | 场景美术 | 已派发 | 续 ENV-06 `609231a`，按 ue-environment-production、create-game-assets、camera-systems 调研可复用植被，独占样板树干、枝叶几何与植被源件、独立环境地图和机位 | 保持原布局，交来源、许可、几何单项对照、复开证据与差量清单。只读接 RTA-03，交主美和 CL-16 |
| RTA-03 | P0 | 渲染 TA | 主美调度 | 续 RTA-02 `57e5cf2`，按 ue-rendering-review、performance-optimization 独占独立试件内 `ENV05/M_Fan0`、`M_Fan1` 材质副本及所需派生贴图，诊断受光与成本 | 交单变量原帧、参数、依赖、性能分项及回退清单，主美审图，ENV-07、CL-16 只读装配 |
| CL-16 | P0 | 客户端 | 待调度 | 续 CL-15 `13c805c`，按 unreal-cpp-gameplay、camera-systems、performance-optimization 独占 Combined 独立验证副本、取证与性能测量 | 先验对照，再按 ENV-07、RTA-03 清单装配。交原速玩家画面、路径与帧耗、内存和 GC 证据，主美和制作人复核 |
| ART-38 | P0 | 主美 | 已派发 | 独占本机 `美术资产库/`，按 CL-15 `13c805c` Combined 和 CL-14 Veil 更新角色、动作与场景，执行[两版规则](DECISIONS.md)及 [ue-rendering-review 交付与清理](../../.agents/skills/ue-rendering-review/SKILL.md#07-交付与清理) | 复验固定入口、预览、收藏与批注。交制作人核对清理清单、前后容量和未验项，本地库不入 Git |
| ART-37 | P0 | 主美 | 已完成 | [UE 原生场景流程](../art/ENVIRONMENT_PIPELINE.md)及[场景技能](../../.agents/skills/ue-environment-production/SKILL.md)已接入，全项目停用旧场景工具链 | 主美 `561da7a` 本地合入第一关 `a5eca60`。制作人已复核入口、配置和归档。保留 `Saved/W/ART-37/` 待主美核对 |
| ART-34 | P0 | 主美 | 复核中 | `1200158`，用 ue-rendering-review、camera-systems 审青衣 v01、静态终审、Veil 和同速新动作 | 汇总跑姿、形变及衔接的前后原帧和退修项，制作人复核，用户定体验 |
| ANIM-05 | P0 | 动作设计 | 已交接口 | ANIM-04 `c8971cd`。用 game-feel、camera-systems 修前跑高抬腿及启停，核后跑、横跑、转向、跳落和切招。仅写动作源 | 用 TA 绑定副本，交 TA-12 动作名、时长、帧率、根位移和改动表。交 CL-15 播放及衔接问题帧，主美审等速对照 |
| TA-12 | P0 | 技术美术 | 已交接口 | TA-11 `7c5f242`。用 blender-character-refinement、ue-rendering-review、performance-optimization 修权重和纠正形态，独占绑定及角色、动画 UE 导入 | 先发 QY_01 绑定副本，接 ART-35、ANIM-05，交 CL-15 可安装包及 63 段回归。主美审形变，客户端验驱动 |
| ART-35 | P0 | 角色美术 | 已交接口 | ART-32 `3d03edd`。用 blender-character-refinement、create-game-assets 核 R2 领肩、腋下、前闪穿摆、带尾与跑姿联动 | 交 TA-12 同姿分区、问题顶点及必要的独立修整候选，主美审形。不得覆盖终审原件 |
| ART-36 | P0 | 主美 | 复核中 | `1200158`，用 ue-rendering-review、camera-systems 对照 ART-31 五图和 Veil 实机 | 交同路原速对比、改善和退化，制作人核版本与性能，用户定体验 |
| ENV-06 | P0 | 场景美术 | 已交接口 | ENV-05 `8a44a9b`。按第一关主树的 ue-environment-production，配合 create-game-assets、camera-systems 优化林线、植被、溪岸和布光，独占环境地图与布景 | 只读装配 RTA-02，交布局、净空、来源和可复开场景包。主美审图，CL-15 验路线 |
| RTA-02 | P0 | 渲染 TA | 已交接口 | RTA-01 `c012af3`。用 ue-rendering-review、performance-optimization 核雾层、叶片与水面高光，限独立着色候选 | 先交材质路径、参数及依赖给 ENV-06，再交同机位单变量对照、成本和回退。主美验视觉，CL-15 验整机 |
| CL-15 | P0 | 客户端 | 已交接口 | CL-14 `3c7cb0a`。用 unreal-cpp-gameplay、camera-systems、performance-optimization 独占新试玩入口、运行配置、判定与采集 | 接两线同版清单，交[独立试玩和回归](#veil-双线优化交接)。主策验玩法、主美验视觉、制作人复核 |
| TA-11 | P0 | 技术美术 | 已交候选 | `7c5f242` 的 R2 绑定、形态与布料试验见 `Handoff/TA11/README.md` | 只读交 TA-12。Chaos Cloth 未满足接入条件 |
| ART-32 | P0 | 角色美术 | 已交候选 | `3d03edd` 服装分区、拓扑与活动区见 `Handoff/ART32/README.md` | 只读交 ART-35，Tail01 仅作试验 |
| ENV-05 | P0 | 场景美术 | 已交试玩候选 | 独占新环境、地形、布景、建筑、布光、地图及新桩源件。用 create-game-assets、camera-systems 和 UE 原生工具 | Opal、Cedar 六件及 Veil 单材质已接入。主美审图，客户端核尺度与接入 |
| RTA-01 | P0 | 渲染 TA | 已交试玩候选 | 独占全新着色库与独立试场。用 ue-rendering-review、performance-optimization 验溪潭、跌水、夜空、雾层及青衣受光 | 十包已由场景岗只读装配。雾层与溪潭高光待体验反馈 |
| CL-14 | P0 | 客户端 | 独立入口可试玩 | 独占隔离玩法入口、碰撞、单活动桩、同源判定及取证。用 unreal-cpp-gameplay、camera-systems、performance-optimization | 本机 `Saved/W/CL-14/Tools/CL14/Play-HillCourt.cmd` 默认 Veil。主策玩法验收待核，主工程未切换 |
| ART-33 | P0 | 主美 | 待用户试玩 | 按 ART-31 五图调度以上现有岗位，用 ue-rendering-review 复核地貌、布景、光影与原速探索路线 | 主美完成五图复核，制作人核对[版本和遗留](PROGRESS_LOG.md#art-33-后山-veil-独立试玩候选)。仅供独立试玩，未正式放行 |
| ART-31 | P0 | 主美 | 确认稿沿用 | [山腰月夜五图](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)仍为视觉基准，前轮视觉监控已结束 | 新版由 ART-33 审核 |
| ENV-04 | P0 | 场景美术 | 历史保留 | 首轮环境交接 `b3db8da`，旧场景未获最终视觉放行 | 禁止接入 ENV-05 |
| CL-13 | P0 | 客户端 | 历史保留 | 首轮联调记录 `6f4c7c7`，旧环境、边界、活动靶与 C3 数据均不转入新版 | 原独立工作树保留 |
| PM-28 | P0 | 制作人 | 进行中 | 以 `eb4c084` 为起点组织 M1 生产、阶段验收和版本管理。汇总至 `Handoff/M1/README.md`，由制作人独占。 | [交付入口](../../Handoff/M1/README.md)保留原件。青衣近景[复审未通过](PROGRESS_LOG.md#pm28-face)，转 ART-30。用户分阶段监看，暂停自动续派，整关验收另计 |
| ART-30 工具 | P1 | 主美、角色美术、TA | 已完成 | 基于 `15b41f7` 整理[精修流程](../art/ART_PIPELINE.md#ai-生成角色原件审查与局部精修)与[项目技能](../../.agents/skills/blender-character-refinement/SKILL.md)。公共工具 `de423d1`，本分支 `59db1dc`。 | `17dc62a` 与 `7b22624` 静态[回归通过](PROGRESS_LOG.md#art30-skill)，[青衣案例](../../.agents/skills/blender-character-refinement/examples/ART30.md)保留复验步骤。已验资产未改 |
| ART-30 | P0 | 角色美术、TA、主美 | 已完成 | `17dc62a` 青衣全身原头局部精修，已交[源件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART30/XiaoYan_Teen_QingYi_ART30.blend)和[五向对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART30/XiaoYan_Teen_QingYi_ART30.png)。沿用 MagicLomix 全身原件，按 create-game-assets、camera-systems 复核 | 按 [v01](../art/ART-15.md) 核发梢、面颊、眉眼与唇角。主美内审、制作人复核和用户终审通过（`7b22624`），[保留项见记录](PROGRESS_LOG.md#art30-face)。仅 Blender 静态，未进绑定、动作或 UE |
| PM-26 | P0 | 制作人 | 已完成 | 汇总第一关 1-3 后山修炼的阶段条件、交付证据及用户终验 | [M1 验收单与 Persistent 启动指令](../qa/M1_ACCEPTANCE.md)。用户已确认标准，结果另验 |
| PM-25 | P0 | 制作人 | 已完成 | 明确制作人对话接手顺序及监督责任 | 制作人按[配置](../../.codex/agents/producer.toml)监督和放行，已通过八个原专业对话按岗接手。主对话只处理排期、验收与版本协调 |
| PM-23 | P0 | 制作人 | 已完成 | 从 `4fe20e0` 整理九个岗位、八项技能、资料入口和验收顺序。原型 `709ebc1` 单独归档 | 本轮八个原专业对话均实读对应岗位配置并使用项目技能，有交接实物。自定义岗位是否自动出现在客户端菜单不在此结论内 |
| PM-27 | P0 | 制作人 | 已完成 | 明确选关、概念审核、验收标准与一次 Persistent 的分界 | [关卡开工](../../AGENTS.md#关卡开工) · [制作人](../../.codex/agents/producer.toml)。[M1 验收标准与一次启动指令](../qa/M1_ACCEPTANCE.md)。用户已确认并启动 |

## 萧炎动作样板交接

1. **隔离。** 按[分支与依赖](../art/ART_PIPELINE.md#美术资产分支与依赖)，各岗从表列提交自建 `Saved/W/<任务号>/`，独写表列范围及本树 `Handoff/<去掉连字符的任务号>/`，临时输出在本树 `Saved/` 下按任务隔离。青衣源件路径相对 `SourceArt/Characters/XiaoYan/Teen/QingYi/`。06 岗独占 UE 导入，安装包只发在 `Handoff/TA13/`，09 岗只装副本。旧树取证以主目录现行任务和决定为准。未接件可先备参考、用例、对照和采集，UE 与 GPU 错峰。
2. **A 现状。** 依据本机 `Saved/Handoff/ArtReview-Wutan/` 的 `MotionPlan.html` 和 `index.html`。按 TA-12 的 `Handoff/TA12/SM5/C.sha256` 核原 Combined 的 72 包及 ANIM-05，另核手面、桩、配置和 CL-18 相对 CL-15 的差量。TA-12 C 含 SM5 修补，是本轮 A 的输入。实战机位不得混入标题镜头。保留原片 184–185 帧角色中心前移 50 厘米的记录，脚滑单独量。
3. **B 仅换动作。** 重心、胸髋、锁骨、手脚和脚掌控制只加在制作副本。烘回 QY_01 原 22 骨、38 形态，核骨名、顺序、层级、骨长、参考姿势与恒等根。保留全部 63 段含三拳各九档，显示和拳面判定同源、同权重。先验起跑、奔跑、急停转身、第一拳和回架，通过后扩到三拳、吸掌接八极崩和收势。B 有问题先修动作或绑定。
4. **C 仅试分帧推进。** GD-11 先核规则，B 通过后复用同版动作，程序是唯一位移来源。保留输入响应、三拳 220/200/320 毫秒结算、原取消窗口和无遮挡终点。按实际碰撞可达距离推进，逐帧记中断前已移距离，不得结算帧重复推进。C 退化单独撤回。
5. **验收。** 同路线、同机位和同输入按事件对齐 30/60 Hz，交原速横排、无特效剪影、四分之一速侧视及四向近景，恢复反馈复看实战。覆盖近远、九档与档间、自由与锁定偏角、挥空、受阻、中断接闪避、空中及跨落地。逐段核 63 段冷加载。普通拳核掌面或两根不同手指接触，八极崩区分扇区劲气与拳面接触。记录误判、穿插、支撑脚滑移、响应与整帧耗时。各岗附版本、输入输出摘要、路径、未验项、回退、释放文件与临时文件清单。发现新误判、重复位移、下颌拉扯、错版或不能回退时保留 A，退责任岗复验。

## 第一章策划交接

GD-09、LD-01、BAL-01 按[分支规范](GIT_BRANCHES.md)从本地 `main` 的 `84da09b` 建独立 `Saved/W/<任务号>/`，分支依次为 `docs/ch01/gd-09-chapter-plan`、`docs/ch01/ld-01-chapter-maps`、`docs/ch01/bal-01-chapter-balance`。上表 `CH01/` 路径从各树 `docs/design/` 起算。沿用第一关 `7429f68` 的剧情与战斗资料，返修以主目录[最新决策](DECISIONS.md)为准。ART-43 第二稿已确认，ART-44 往返交互待审。按 1-1 至 6-2 关联，分清独立试玩与剧情串联。

本轮由 02 岗向既有 16、15 岗正式对话各转派一次，两岗并行。以 GD-09 `568bd06`、LD-01 `a7be33b`、GD-10 `f93f552` 和主目录现行决定为共同依据。分支未合入，须按版本查对应专树。纳戒就是背包，古戒品阶与各阶容量未定。后山引导、按键呈现和赴礼条件须经用户审核，不把旧五步或新提案写成门槛。

剧情稿由 16 岗直接提请用户审核，无需等待数值交付。02 岗核同版操作和进度，汇总两岗结果。各岗交可打开的入口、提交号、依据、验证、未验项和清理清单。局部冲突交制作人，继续独立部分。本轮仅策划，本地中文提交，不合入、不推送、不启动资产或功能制作。

## ART-39 树林样板

本次只做独立 UE 样板。以[五图](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)和用户截图 `codex-clipboard-62a0d596-9941-414b-9507-1d42f350f4f9.png` 的红框树冠、左侧灌木及相邻林缘为目标。对照 CL-15 Combined 的 201 包，含 TA-12 C + SM5、ENV-06 和 RTA-02。保留地貌、月夜光色、活动桩、训练净空、路线、碰撞和相机。

1. 三个专业岗各从任务行所列的第一关专树版本续建 `Saved/W/<任务号>/`，按第一关主目录现行岗位和[场景流程](../art/ENVIRONMENT_PIPELINE.md)执行。只写各自新树，交接在各树 `Handoff/<去掉连字符的任务号>/`。不覆盖原件或存量入口。植被原始贴图归场景岗，渲染岗限本轮材质试件和新派生图，不移交共享母版。各自交路径、SHA256、增删替换与依赖，摘要不符先停对应装配。
2. 核准红框所指网格和材质。先分开验证枝干到叶簇的自然连接、边缘透空和叶片明暗，再看合样。保留原曝光和玩家可达机位，标明不同机位或诊断设置。正侧、近远及移动转镜检查平片、悬浮、青白亮斑、重复和闪烁。主美直接比对确认稿与玩家原帧。
3. 重型构建、GPU 测量和录制错峰。沿用 RTX 5060、D3D12 SM5、720p 同路线，分开原速录制与无截图交替三组计时。记录均值、P95、P99、峰值、样本数及 GPU 分项，重复探索和复位核内存、对象与 GC。分列与 Combined 的差值和相对 Veil 的目标差距，缺测项注明。各岗附本岗[清理清单](../../AGENTS.md#派单与交接)，保留必要证据与回退。

## Veil 双线优化交接

主美负责调度和两线监督。六个制作岗各从任务行提交建新树，先发 `Saved/W/<任务号>/Handoff/<去掉连字符的任务号>/README.md`，列可读接口、版本、包路径和唯一写入人。旧树中的任务表可能较早，以第一关本表和当前岗位配置为准。只读[Veil 试玩基线](PROGRESS_LOG.md#art-33-后山-veil-独立试玩候选)，原入口、旧脚本、资产库与上游工作树保持不动。

1. **动作。** 在同速同机位下分辨动画、姿势驱动、播放倍率和实际位移。先验新绑配原动作，再接修订动作。正侧背及玩家机位核膝峰、脚离地、步长、支撑脚滑移和重心，不以降速掩盖。保留 QY_01、战斗时序及程序位移。新手面拓扑已变，CL-15 须按新闭拳实物重算判定并复测拳距，禁用 Veil 旧手面验收。
2. **场景。** 从 Veil 完整装配取对照，沿用[原生隔离条件](#后山原生重制交接)。RTA-02 独占专树内 `RTA01/M_Ridge`、`M_Pool` 候选，按差量清单交接。ENV-06 先用原十包作对照，换包复开后交地图及实装材质版本。核主视角、溪潭、右路和逆向回场，保留直径 12 米净空、单活动桩、近桩淡出与转锁恢复。
3. **装配。** CL-15 以 Veil 的 203 包为对照，未变通用包复用原摘要。仅按责任岗明确交付的路径和摘要增删替换，角色与动画取 TA-12，场景取 ENV-06，渲染取其指明的 RTA-02 版本。重复路径同摘要只取一次，异摘要或依赖缺失先停该项，禁止整树覆盖、回落旧包或自动移交共享材质。先分别对照角色线、场景线，再合景交独立入口和分项回退。
4. **复验。** 重型构建、GPU 取证和性能实测错峰，在测者优先。CL-15 以同设备、画质、分辨率和路线核教学、重练、双轮 PIE 与原速实机。无截图稳定段列帧耗均值、P95、峰值及样本量，重复探索和复位对比内存、对象数、垃圾回收次数及停顿，未测项单列。各岗回执附原帧、提交、复测、释放与[清理清单](../../AGENTS.md#派单与交接)，仅清本岗确认可再生的临时件，保留证据和回退。

## 后山原生重制交接

基线 `d210111`。沿用[五张确认稿](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)与青衣方向。按[最新决定](DECISIONS.md)彻底隔离旧环境和衍生资产，保留回访空间，暂不新增交互系统。各岗位在 `Saved/W/<编号>/` 独立工作，回执依次为 `Handoff/ENV05/`、`Handoff/RTA01/`、`Handoff/CL14/`。主美负责首批调度和视觉反馈，不重复派单。

- **空间与文件。** 路径根为 `/Game/Doupo/Environments/HillCourt/`。ENV-05 在 `ENV05/` 发布零变换 `L_HillCourt_Native`、独立 `Target/SM_TrainingTarget` 及 `layout.json` 回执。环境层不放玩家或固定靶。UE 厘米，面谷 −Y，左 −X，玩家脚底 (0,350,0)，桩底 (0,−200,0)，新桩高 160、半径 26。水线在 12 米训练区外。RTA-01 只写 `RTA01/` 及自有试件，ENV-05 按交付版本只读装配。CL-14 依新布局重建路线、碰撞和镜头避障。
- **版本与错峰。** 接口、独立建模、着色设计和客户端逻辑可并行。重型 UE 构建、着色器编译和 GPU 取证错峰，先让在跑作业结束。同等就绪时先 RTA-01 独立验证，后 ENV-05 合景，再 CL-14 同版采集。TA-11 布料实测错开上述窗口，ART-32 继续分区。回执记录占用、释放、提交、路径与摘要，按交接事件推进，不常驻轮询。
- **CL-14 隔离清单。** 检查 `DefaultEngine.ini` 默认入口、`Doupo.cpp` 编辑器预览、`TrainingScene.cpp` 流送与试件回退、旧桩和 Veil 材质。查 `TrainingCourt` 旧三岩、入口及 PIE 测试、`Tools/Training` 对旧包的固定要求。新入口缺资产时明确报错，不回落到旧环境或占位物。
- **判定与发布。** 核对 `TrainingContact.cpp` 的旧尺寸、CRC、4792 面假设及测试数据。禁止读取或改名复用旧 `Config/Training/C3`，按新靶实体、可追溯角色与动作源独立生成和验证。核 `DefaultGame.ini` 的 MapsToCook、DirectoriesToAlwaysCook 与 `Doupo.Build.cs` 的 target、hands、arc、yield 暂存依赖。随回执交来源、软硬引用、加载日志、构建清单及清理记录。按[验收单](../qa/M1_ACCEPTANCE.md)核实隔离。保留原入口，制作人复核前不并入或替换默认版。

## 青衣绑定与衣物交接

以[青衣 v01](../art/ART-17.md)、[ART-30 静态终审](PROGRESS_LOG.md#art30-face) `7b22624` 和 TA-10 的 QY_01 为准。ANIM-04 `c8971cd` 的 `Saved/W/ANIM-04/Handoff/MotionLibrary/ART30_Trial.blend` 仅作复现对照。两岗回执路径相对各自工作树，记录提交、网格版本、未验项、回退、清理和文件释放。仅 TA-11 写绑定，ART-32 候选若改变顶点顺序，先核对映射再接入。

1. **头颈与衣物。** 第一拳 0.220 秒和前闪峰值核正、侧、斜面与静态原貌。按主美提出的目标，剔除头骨整体运动后，无表情保护区偏差 ≤0.5 毫米。握拳、眨眼、领袖及裆膝形变另验。下摆和黄色带尾在独立 UE 副本比较纯蒙皮与 Chaos Cloth，覆盖转向、急停、跳落、闪避、出拳、复位及 30/60 Hz 的碰撞、稳定性和开销。未跑通的项标受阻并留证。
2. **后续交接。** 已转[ART-34 与 CL-15](#veil-双线优化交接)。本轮用纯蒙皮加纠正形态，保留纯蒙皮回退。实时布料试验单列，候选不替换正式资源。

## 后山制作与交接

青衣 v01 沿用。新场景以 ART-31「山腰月夜」为准，以下 ART-27、ENV-03 对应首批 C 稿。首批基线 `eb4c084`，已合入的任务工作树已[收尾](PROGRESS_LOG.md#pm28-branches)。新任务从当前第一关分支另建，按 `git worktree list` 确认工作路径。按[岗位配置](../../AGENTS.md)使用技能。制作人维护本表。专业岗在各自产物旁记录自测、未验与文件释放状态，由制作人据此更新。二进制单写，原型 `709ebc1` 只作对照或逐项核准复用。

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| GD-08 | P0 | 主策划 | 进行中 | 主策划独占 `docs/design/GD-06.md` 与 `data/combat_params.json`。核对教学、跳跃、空中操作、闪避、拳距和场地净空。改值先交同版新旧对照，由制作人核准后同步 | `3214e9e` 首 11 项、`0f5a273` [近桩与闪避 5 项](../../data/combat_params.json)已交，`ccfc864` 实读。保留 [GD-06 实触与 19 项](../design/GD-06.md)，主策核配置与正式回归 |
| ART-27 | P0 | 主美 | 进行中 | 按[青衣确认稿](../art/ART-17.md)补前置四图与头发结构，按[月下独练](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)补机位、木靶和布局 | [青衣](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/README.md) `65a8a89`、[后山](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md) `03116a6` 前置通过。主美独占 `Handoff/M1/Art/` 和 ART27 设计，`300cb12` [试绑、灰盒及定妆对照](../../Handoff/M1/Art/README.md)已交。复核后颈、同版实机 A/B 与原速动作，交制作人 |
| ART-28 | P0 | 角色美术 | 已完成 | 用 [MagicLomix](../../.agents/skills/magiclomix-modeling/SKILL.md) 按全身比例验证青衣头部或发型的一件小样 | [头部](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/README.md) `c078a44` 已用 1/1。眼区修订 `fbd4881` 经主美和 [TA](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/Head_Edit02.md) 复核，已用在 `c902ffd`，颈肩和成品动态转 ART-29、TA-10 |
| ART-29 | P0 | 角色美术 | 已完成 | 萧炎 · 少年期 · 青衣。按 `65a8a89` 四图和 TA 比例，用 magiclomix-modeling、create-game-assets 交全身原件、分件与同光对照。按验收范围修形、定 UV、做烘焙和材质 | 工坊全身 1/1。由[锁形](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/README.md)、[三槽 UV](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/UV05/README.md)到 [Bake05](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake05/README.md) `f553785` 与[后颈单图](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Nape/README.md) `2f80596`。`fe59051` 补正式交接，源件已释放。主美、TA、客户端与制作人核过，实机随 TA-10 复看 |
| ENV-03 | P0 | 场景美术 | 历史保留 | [原版 A01](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.md)与[旧 36 包清单](../../Handoff/ENV03/VeilD/Moonlit.sha256)仅供版本追溯 | 当前场景和新靶禁止引用 |
| CL-12 | P0 | 客户端 | 进行中 | 按 unreal-cpp-gameplay、game-feel、camera-systems 和 performance-optimization 做主工程后山入口、输入、跳闪、教学、镜头、特效接口、HUD 与实测 | 独占 Source/Doupo、Config、Tools/Training、玩法地图、UI/Training、Audio/HillCourt 及 `Handoff/M1/UE/`。`662415c` [补闪](../engineering/CL-12.md)、`299a76b` 复位和地面拳距已试拍。因跳后近距首拳穿靶退修。核连续出招、跨落地、收招和退出码，动作、TA、主美、主策复验，制作人冻结后方可跑主工程 |
| TA-10 | P0 | TA | 进行中 | 试绑、导入、骨架与动作接口。写 Tools/TechArt/TA10 及角色 Rig/TA10 | 独占 `Content/Doupo/Characters/XiaoYan/Teen/QingYi/`。正式 [CL05Nape](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.json) `fb9c708`，`58483ec` [定妆照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/README.md)与[旧版清单](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/History/CL05/Release.sha256)已交。74 包独立复核通过。成衣同版复看发际、眼周、肩袖、腰腿、手和流送 |
| ANIM-03 | P0 | 动作设计 | 进行中 | 在角色 Animation/ANIM03 内，按 game-feel、camera-systems 与 create-game-assets 做独立后闪、跳跃与空中动作，复核跑停、三拳与双招 | [独立后闪](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/ADOPT.md)、[双臂](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/HEM04.md)与[试穿](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/HEM05.md)已验。`0869b9f` [横起与近绕交接](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/SHIFT.md)采用 Shift02、Join02。成衣复核 30 Hz 右绕第 99 帧、落脚、受阻、转招和原速后闪，交主策 |
| VFX-03 | P0 | 特效设计 | 进行中 | 按 unreal-niagara 交斗气、三拳、牵引、爆发、中断与清理。独占 `Content/Doupo/FX/VFX03/`、`Tools/VFX/VFX03/` 与 `Handoff/VFX03/` | `3e0d5fe` 六套特效与[预热](../../Tools/VFX/VFX03/P1-FirstDraw.md)，`5631214` 气痕经 `dbcd52e` 预热修订和 `514eade` [双档首击复验](../../Handoff/VFX03/B4/README.md)可合样。成品重看侧拍、越肩、空招、复位与木桩回切 |
| PM-24 | P0 | 制作人 | 已完成 | 汇总两份小样实际耗时、额度、返修与复现结果，裁定各自是否具备继续生产条件 | `c078a44`、`603bb1d` 与 `1e82f7a` 源件、独立读回、耗时和实际选用见[进度](PROGRESS_LOG.md)。准入试绑和 UE 空间联调。正式成品引用与实机验收由 PM-28 跟进 |
| QA-02 | P0 | 主策划 / QA | 进行中 | 主策划独立复核 19 项，查同版、缺项、错判与 C2 连续性。独占 `Tools/QA/M1/`、本岗 `Saved/QA02/`、`Handoff/M1/QA/` | 按 game-feel、camera-systems 和 unreal-cpp-gameplay 核 [19 项](../qa/M1_ACCEPTANCE.md)。`d15f408` 分验窗口零输入和离屏自动键鼠，`8a810a5` [清单](../../Tools/QA/M1/live.py)拒收混版。`9ba8ebd` [采集表](../../Handoff/M1/QA/README.md)已交。Air01 非零退出拒收，Air02 近距穿靶退修。复核结算与动作，正式采集前保持未验 |

<details>
<summary>后续章节与共享能力储备（未派单）</summary>

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| CL-03 | P1 | 客户端 | 待开始 | 完成格挡、跳跃、双资源、斗技、灼烧、引爆和战斗 HUD | 沿用主工程规则，跳跃先在第一关验证，复核 [技能规格](../design/SKILLS.md) |
| CL-04 | P1 | 客户端 | 待开始 | 完成两阶段狮王、预警、破韧与极限闪避反馈 | 接 CL-03，覆盖 [招式与转阶段](../design/BOSS/AMETHYST_LION.md) |
| CL-05 | P1 | 客户端 | 待开始 | 串联祭坛、山道、Boss 战、炼化、重生和整局重开 | 接 CL-04，复核 [关卡事件](../design/LEVELS/MOUNTAIN_TRIAL.md) |
| QA-01 | P1 | QA / 主策划 | 待开始 | 完整试玩并记录连续三局战斗时长、异火循环、招式可读性与尺度 | 接 CL-05，填写 [验收清单](../qa/ACCEPTANCE_LIST.md) |
| GD-04 | P1 | 主策划 | 待开始 | 依据试玩反馈调整战斗数值和尺寸并记录复测结论 | 接 QA-01，回写 [数值配置](../../data/combat_params.json) 和对应规格 |
| ART-03 | P1 | 04 角色美术 | 待开始 | 负责魔兽山脉历练装、背带及玄重尺与角色的一体装配，标明通用和替换部件。独立造型先由 PROP-03 试制 | 待用户选型、另行派单后评估绑定，不复用白衣模型。现有角色与武器写权不转移 |
| ART-04 | P1 | 美术 | 待开始 | 提供紫晶翼狮王常态和狂化轮廓、攻击朝向及动作参考 | 对照 [Boss 规格](../design/BOSS/AMETHYST_LION.md) |
| ART-05 | P1 | 美术 | 待开始 | 设计祭坛至平台的场景分区、地标和战斗视野 | 依据 [场景需求](../art/ENVIRONMENTS/MOUNTAIN_TRIAL.md) |
| TA-03 | P1 | TA | 待开始 | 验证持尺与背负挂点、越肩遮挡和动作关键帧 | 接 ART-03 及正式绑定，交付挂点说明与动作时序 |
| ART-06 | P2 | 美术 | 待开始 | 整理药老、黑色古戒、纳兰嫣然等开篇人物与道具需求 | 结合 [章节规划](../narrative/WORLDBUILDING.md) 核对出场与造型 |
| GD-05 | P2 | 主策划 | 待开始 | 明确第 1 关教学到第 2 关的能力继承，再细化第 3 关双火机制 | 见 [角色成长](../design/CHARACTER_GROWTH.md) |

</details>

## 登记与追溯

- 状态依次使用待开始、进行中、待验收、已完成。受阻时注明阻塞步骤和下一步。P0 为当前阶段，P1 为后续衔接，P2 为储备。未派单的 P0 也不能直接开工。
- [主干历史任务](../archive/BASELINE.md)保留原有待验收、受阻和已完成状态。历史待验项按需重新派单，不能默认为通过。后续需要再次核查的有工具结算归属、正式骨架兼容、脚本桥接与打包。
- [原型任务快照](https://github.com/Joemzl/Doupo/blob/709ebc151cd4c23802a60c19d519d3f07043245a/docs/project/TASKS.md)保留 PM-13 至 PM-22、GD-07、ART-25/26、ENV-02、TA-09、ANIM-02、VFX-02 和 CL-11。新编号沿用各岗位全项目最大值递增，不复用历史编号。
