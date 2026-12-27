# 设计与制作决策

用户拍板后由制作人登记方向、依据和影响。待评审项写入[任务清单](TASKS.md)，数值只在对应配置维护。历史决定被替换时标明接续关系。

| 主题 | 已确认的方向 | 依据 |
| --- | --- | --- |
| 工程路线 | 在 UE 内完成制作流程，沿用已整理的战斗数值与手感基线 | [客户端交接](../engineering/README.md) |
| 第一章范围 | 加玛帝国篇共六关，最后以限时生存和击破护罩突围收尾，击杀云山留给第二章 | [剧情与改编](../narrative/WORLDBUILDING.md) |
| 异火成长 | 第 2 关借用骨灵冷火，第 3 关收服青莲地心火并解锁双色佛怒火莲 | [成长节点](../design/CHARACTER_GROWTH.md) |
| 战斗方向 | 未锁定朝镜头前向出招，锁定后朝目标出招。移动输入决定闪避方向，空中可出招 | [手感基线](../design/COMBAT_FEEL.md) |
| 动作时机 | 正式动作按动画关键帧触发命中和位移，收招决定后摇，再回填时序 | [战斗设计](../design/COMBAT.md) |
| 协作方式（PM-02） | 制作人协调八个专业对话。原美术担任主美，角色、场景、动作、特效分别交付，主策划、客户端和 TA 按职责核验。共用任务清单和进度记录 | [协作约定](../../AGENTS.md) |
| CL-01 客户端 | 第一章按单机、剧情固定招式设计。Windows 键鼠与 PIE 首验，C++ 实现战斗结算，蓝图承接表现。原独立客户端方案已由 CL-09、CL-10 的[主工程方案](../engineering/README.md)取代 | [架构与交接](../engineering/CL-01.md) |
| CL-02 转向与缓存 | 普攻前摇可转向，进入判定阶段后固定本段朝向。出招缓存按真实时间保留 0.40 秒，避免慢放后执行过早输入 | [白模验收](../engineering/CL-01.md) |
| PM-04 制作顺序 | 后山修炼先做萧炎单人样板，现有角色美术专管萧炎。原定白模已由 CL-10 清理，回归使用主工程规则测试，第一关补齐后顺序制作。后续按出镜需求安排专岗 | [路线与人员规划](ROADMAP.md) |
| ART-14 建模工具 | 2026-12-26 用户确定角色建模用 MagicLomix，场景用 AGE Studio + Genesis。AGE 角色试件未达到正式造型要求。白衣旧资产保留决定已由 ART-17 和 ART-18 取代，沿用各岗 UE 验收流程 | [操作与交接](../art/ART_DIRECTION.md#建模工具与交接) · [角色对照](../art/ART-13.md) · [工坊验证](../art/ART-12.md) · [场景验证](../art/ART-10.md) |
| ART-15 漫画时期 | 用户指定萧炎采用漫画后期人物画风。后期缺少出场参考的人物可使用前期画风，明确示例为萧宁、云山。服装方案与现有模型调整另行验收 | [跨期对照与试稿](../art/ART-15.md) |
| ART-15 萧炎头部 | 用户确认 v01 的脸型与发型符合预期。后续萧炎造型以此为面部和发型基准，青衣服装见下方 ART-24 决定 | [已确认的概念稿](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) |
| ART-17 白衣版废弃 | 用户明确白衣萧炎只供复盘，原先作为技术占位、生产与验收基线的建议失效。[清理记录](../art/ART-18.md)保留，青衣正式制作另行派单 | [制作阶段与前置检查](../art/ART-17.md) |
| ART-19 角色资产分期 | 用户确定重要角色资产必须标明剧情时期与服装。按角色、时期、服装分层存放，注明适用剧情，保留各成长阶段和换装版本 | [角色资产规范](../art/ART_DIRECTION.md#重要角色的时期与服装) |
| ART-24 青衣造型 | 2026-12-27 用户确认萧炎 · 少年期 · 青衣 v01 整体造型通过，适用于第一章第 1 关后山修炼。四视图结构、三维与实机另验 | [青衣基准](../art/ART-15.md) |
| ART-24 后山视觉 | 2026-12-27 用户选定 C「月下独练」v01，适用于第一章第 1 关 1-3 后山修炼。机位、木靶结构与实机表现另验 | [确认稿与评审记录](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) |
| PM-12 研发基线与分支 | 2026-12-27 用户确定以 1966da6 为研发基线。分支按章、关、小节和任务编号命名，独立于制作顺序。第一关使用 `level/ch01-lv01-wutan`，覆盖 M1 至 M5。Git 提交说明使用中文 | [Git 分支规范](GIT_BRANCHES.md) |
| PM-23 岗位与验收 | 2026-12-27 用户同意采用制作人和八个专业 Agent，保留原专业对话，专项操作放到项目技能。制作人组织和验收，不承接具体实现，用户对范围、优先级和最终体验拍板 | [职责与派单](../../AGENTS.md) |
| PM-23 原型归档 | 沿用 PM-12 的主干基线和关卡代号。原型 `709ebc1` 归档供对照，五步教学、实机录像与本地试制资产留在原型分支。PM-13 的本地替代方案仅是该轮试制记录，正式制作仍执行 ART-14 | [分支规范](GIT_BRANCHES.md) · [放行条件](ROADMAP.md#后山修炼交付条件) |
| PM-25 制作人接手 | 用户确定，承担制作人职责的对话先完整阅读岗位配置，再按各岗职责监督执行。专业实现与返修由责任岗完成 | [制作人配置](../../.codex/agents/producer.toml) · [接单](../../AGENTS.md#接单) |
| PM-27 关卡制作授权 | 2026-12-27 用户确定章节与各关玩法，选关并审核主美概念图，确认验收标准后启动一次 Persistent。此后由制作人指挥专业岗、裁定实施细节、组织返工并按标准交付。中间验收由团队完成，保留用户对范围、重大变更与最终体验的决定权 | [关卡开工](../../AGENTS.md#关卡开工) · [制作人](../../.codex/agents/producer.toml) |
| PM-28 后山开工 | 2026-12-27 用户确认 M1 验收单并启动。范围为第一章第一关 1-3，沿用青衣 v01 和后山 C 稿。制作人组织阶段验收及返修，交付同版主工程试玩。限本地第一关及任务分支，不推送、不合入主干，不新增消费授权 | [M1 验收单](../qa/M1_ACCEPTANCE.md) · [任务](TASKS.md) |
| PM-28 素材与服务 | 用户于 2026-12-27 同意本轮将青衣 v01 和「月下独练」C 稿交给 OpenAI ImageGen 深化设计。审核后的角色视图可交 MagicLomix / Tripo，场景设计与布局可交 AGE Studio / Genesis 及其个人订阅模型。仅用已有个人订阅覆盖的额度，不充值、不用团队积分、不传仓库、漫画原件或账号信息。各工具独立查用量和归属 | [角色预检](../../.agents/skills/magiclomix-modeling/SKILL.md) · [场景预检](../../.agents/skills/age-genesis/SKILL.md) |
| PM-28 个人额度 | 2026-12-27 用户确认工坊 H3.5 当前「个人积分」属于已授权额度。含发头部与全身**各限提交一次**，不充值、不切团队，遇额外费用即停。用户确认 AGE 当前 OpenAI Codex OAuth 为个人订阅，Genesis 员工身份用于本地工具且不另计费。只安装本轮独立工作流，不发布团队、不用云素材。出现团队扣费即停 | [角色预检](../../.agents/skills/magiclomix-modeling/SKILL.md) · [场景预检](../../.agents/skills/age-genesis/SKILL.md) |
| PM-28 三岩联调 | 制作人依主策划和场景岗复算，将 `2578558` 的三岩中心和凸轮廓沿 +Y 平移 40 厘米一次，保留 X、高度和玩法边界。定点 L(−280,−315)、C(−50,−390)、R(260,−325)。按修订后坐标直接落位，不二次偏移 | [机位与空间](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md) · [玩法](../design/GD-06.md) |
| PM-28 样件放行 | 制作人依据两线实物、主美、TA 与客户端复核，准许沿用本轮工坊头身和本轮 Genesis 网格推进试绑、空间验证。工坊头部与整身各一次已用完。保留原件，另存修整。动作联调用 C 护手、B 支撑与回架、JumpB 蹬伸，正式采用等同版实机核验 | [角色](../art/ART-17.md) · [后山](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) · [动作对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/BACK_C.md) |
| PM-28 后闪双段联调 | 制作人按动作、TA 与原速盲审更正上一轮单段取法。后闪及回架均取 `d0610ba` 的 Back_C2，同版接续。位移 0.28 秒，独立回架 0.20 秒，不延长输入锁。以 UE 实机复验后定案 | [取段表](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/take.json) · [跨段测量](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/BACK_C2.md) |
| PM-28 试身联调 | 制作人按主美、TA 和角色岗意见，采用 `19440d8` 双姿同源、`65af085` 首绑及 `e697dbe` 独立试用包验证实际形变。动作先测同版 30 段，另验 15 段近身短打。位移保持程序单一来源，实物拳面和偏角、空中接触另验后再调配置。试用件不作为成品路径 | [试用包](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/README.md) · [短打](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/SHORT.md) · [验收](../qa/M1_ACCEPTANCE.md) |
| PM-28 接触复测 | 制作人批准手型二版、原 110 cm 扇形上限和 66 cm 防穿下限作联调，按拳次和预估距离选上身姿态。命中须复核当刻实际拳面与桩身。保持自由朝向、程序位移与 140 cm 教学临界，留 70/66、82/108 及空中、偏角反例。实测通过再定配置 | [Hand02](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/Hand02.md) · [拳路](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/README.md) |
| PM-28 镜头与精修预算 | 主美、制作人同意试验臂长自由 430 / 锁定 485、支点高 140、右偏 85 cm。主策划建议近身锁定切向限速 180°/秒与 210°/秒分测，自由移速、前后向、跳跃和闪避不变。角色 LOD0 先按首绑 300,426 三角、3 槽与 2 套 2K 纹理安排，优先保脸、肩袖和手指。二版连续形变复核后方可精修 | [首轮镜头](../design/GD-06.md) · [试绑交接](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/TrialB.md) · [分区与工时](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/HemStudy02/TrialB.md) |
| PM-28 后撤及起跳取段 | `07adc88` 的 C3 承接早先 C2，通过原速对照的逐帧复核，选后撤、回架与起跳三段进实机。保留原落地，450 cm / 280 ms 程序位移、200 ms 可中断回架，起跳不额外延时。已知静态阻挡只调落脚，未知突停不提前做预判。整套待实际角色与原速实机复测 | [时点](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/MOTION.md) · [峰速对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/Peak.jpg) |
| PM-28 近身与镜头候选 | 制作人按主策、主美及实机试拍，选锁定切向 180°/秒、自由与锁定臂长 430/485 cm、支点 140 cm、右偏 85 cm、近身偏角 25°、俯仰 −14°、4∶3 输入 FOV 68°。保留 140 起手、110 初筛和 66 防穿，实际末端须出拳掌面或两根不同手指接触实体桩。`6c40383` 贴身收肘联调，单指或饰件不计。主策维护本关 `training_hill_court`，客户端消费，通用参数不变。完整实机复验后定版 | [配置](../../data/combat_params.json) · [九档](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/CL.md) · [收肘对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/YIELD.md) |
| PM-28 青衣试穿与后山复验 | 实际连续形变下 16° 抬腕仍碰带，试穿 B 选 18°，不叠加。锁定近桩另取 66、108 cm 左右小步联调，其他步态和程序位移保持。前摆上翻、急停陷地、二拳视线须复验。后山采用第八版近景增量，装配以完整 35 包为准 | [试穿 B](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Wear.md) · [小步](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/STEP.md) · [场景](../../Handoff/ENV03/UE08/README.md) |
| PM-28 试穿返修 | 先复验锁定 66°、自由 50° 近身连续镜头，保留原配置作对照。锁点贴桩，避障不能切开岩面。三拳和八极崩踏步仅改下肢姿势，角色位移和判定由程序一次结算，跨落地不补判。通过双档和原速同版复验后再定正式参数 | [急停与跑跳](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/EDGE.md) · [踏步](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/PUSH.md) · [客户端](../engineering/CL-12.md) |
| PM-28 青衣分区精修 | 采用原造型与眼部驱动。先做独立头脸、发束及已验区小样。闭眼须消除眼周白块，抬头无下颌黑带。前摆与手臂同版看双向起停与混合，腰摆及整身通过后再定全身拓扑 | [分区依据](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/WearProof/README.md) · [青衣](../art/ART-17.md) |
| PM-28 落脚与崩击反馈 | 保留 `584de9e` 出拳承重和 B02 腕路。自由横跑以 [PassSide](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/PASS.md) 试接。B4 终距 170 cm，八极崩保留 320 cm 斗气范围，仅一次命中驱动短气痕，90 ms 内收掉。主美和主策同意，实装双档后再验 | [动作](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/WEAR3.md) · [气痕与分镜](../../Handoff/VFX03/B4/README.md) |
| PM-28 局部试烘 | [分区试排](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Zone02/README.md)仅按清单面号烘焙，颏下、耳下和戒绳分别防误投射，检查扩边、缩小、基础色、法线、材质及同姿受光。腰摆先修横跑黑片、带尾与侧衩，整身通过动态复验才定稿 | [TA 独立核对](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Zone02.md) · [装配顺序](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Assembly03.md) |
| PM-28 近身构图与复练 | 采用 `0f5a273` 的 16 项配置进入集成。正对近锁 66°、自由 50° 已含基础偏转，108 至 170 cm 连续过渡。大角度闪避跟随上限 255°/秒，近裁 8 cm。避障保留抬高和缩臂，操控轴不随光学侧偏转动。实时自动输入延后 50 ms 松开 W，普通玩法与固定用例不改 | [参数及对照](../design/GD-06.md) · [镜头交接](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/OPTIC.md) · [逐场回执](../../Tools/Training/Provenance.ps1) |
| PM-28 正式精修 | [B03f](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Wear03f.md)通过服装可动性复核，制作人放行 [ART-17 第 4 步](../art/ART-17.md)。采用 Hem05 单替换、左 18° 右 12°、补边及带尾随动，脸颈修形只用一次。保留骨、手面和眼睑驱动，先收右衩内贴边，再封 UV。局部实烘含腰带，主美、TA 复核后全身。落地与松键继续独立修，成品须重跑全套动作和镜头 | [前摆](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Hem05/README.md) · [试烘](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake02/README.md) · [动作](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/WEAR06.md) |
| PM-28 材质与补练 | 保持月夜曝光。青衣、发色、皮肤、带尾按主美意见在材质上分开调，优先复查背面近黑和 128² 至 256² 缩小漏色。保留木桩碰撞和自由转向，持续遮身先看局部淡出对照。教学仅在下一步可完成时推荐按键，技能本身是否可用仍按原判定，过期不改接招窗 | [实烘](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Bake02.md) · [后山用例](../design/GD-06.md) |
