# 设计与制作决策

用户拍板后由制作人登记方向、依据和影响。待评审项写入[任务清单](TASKS.md)，数值只在对应配置维护。历史决定被替换时标明接续关系。

**全项目场景制作以 ART-37 为准。** 按[UE 原生场景流程](../art/ENVIRONMENT_PIPELINE.md)接单。下表早期场景工具、额度、试件、旧布局及回执只供溯源，不能作为开工授权或复用依据。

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
| ART-14 建模工具 | 2026-12-26 用户确定角色建模用 MagicLomix。原场景选型已由 ART-37 取代，白衣旧资产决定已由 ART-17 和 ART-18 取代 | [角色对照](../art/ART-13.md) · [工坊验证](../art/ART-12.md) |
| ART-15 漫画时期 | 用户指定萧炎采用漫画后期人物画风。后期缺少出场参考的人物可使用前期画风，明确示例为萧宁、云山。服装方案与现有模型调整另行验收 | [跨期对照与试稿](../art/ART-15.md) |
| ART-15 萧炎头部 | 用户确认 v01 的脸型与发型符合预期。后续萧炎造型以此为面部和发型基准，青衣服装见下方 ART-24 决定 | [已确认的概念稿](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) |
| ART-17 白衣版废弃 | 用户明确白衣萧炎只供复盘，原先作为技术占位、生产与验收基线的建议失效。[清理记录](../art/ART-18.md)保留，青衣正式制作另行派单 | [制作阶段与前置检查](../art/ART-17.md) |
| ART-19 角色资产分期 | 用户确定重要角色资产必须标明剧情时期与服装。按角色、时期、服装分层存放，注明适用剧情，保留各成长阶段和换装版本 | [角色资产规范](../art/ART_DIRECTION.md#重要角色的时期与服装) |
| ART-24 青衣造型 | 2026-12-27 用户确认萧炎 · 少年期 · 青衣 v01 整体造型通过，适用于第一章第 1 关后山修炼。四视图结构、三维与实机另验 | [青衣基准](../art/ART-15.md) |
| ART-24 后山视觉（历史） | 2026-12-27 用户选定 C「月下独练」v01，后由 ART-31 山腰月夜 B 五图取代 | [确认稿与评审记录](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) |
| PM-12 研发基线与分支 | 2026-12-27 用户确定以 1966da6 为研发基线。分支按章、关、小节和任务编号命名，独立于制作顺序。第一关使用 `level/ch01-lv01-wutan`，覆盖 M1 至 M5。Git 提交说明使用中文 | [Git 分支规范](GIT_BRANCHES.md) |
| PM-23 岗位与验收 | 2026-12-27 用户同意采用制作人和八个专业 Agent，保留原专业对话，专项操作放到项目技能。制作人组织和验收，不承接具体实现，用户对范围、优先级和最终体验拍板 | [职责与派单](../../AGENTS.md) |
| PM-23 原型归档 | 沿用 PM-12 的主干基线和关卡代号。原型 `709ebc1` 归档供对照，五步教学、实机录像与本地试制资产留在原型分支。PM-13 的本地替代方案仅是该轮试制记录，角色按 ART-14，场景按 ART-37 | [分支规范](GIT_BRANCHES.md) · [放行条件](ROADMAP.md#后山修炼交付条件) |
| PM-25 制作人接手 | 用户确定，承担制作人职责的对话先完整阅读岗位配置，再按各岗职责监督执行。专业实现与返修由责任岗完成 | [制作人配置](../../.codex/agents/producer.toml) · [接单](../../AGENTS.md#接单) |
| PM-27 关卡制作授权 | 2026-12-27 用户确定章节与各关玩法，选关并审核主美概念图，确认验收标准后启动一次 Persistent。此后由制作人指挥专业岗、裁定实施细节、组织返工并按标准交付。中间验收由团队完成，保留用户对范围、重大变更与最终体验的决定权 | [关卡开工](../../AGENTS.md#关卡开工) · [制作人](../../.codex/agents/producer.toml) |
| PM-28 后山首轮开工（历史） | 2026-12-27 用户确认 M1 验收单并启动。范围为第一章第一关 1-3，沿用青衣 v01 和后山 C 稿。制作人组织阶段验收及返修，交付同版主工程试玩。限本地第一关及任务分支，不推送、不合入主干，不新增消费授权 | [M1 验收单](../qa/M1_ACCEPTANCE.md) · [任务](TASKS.md) |
| PM-28 素材与服务（历史） | 2026-12-27 首轮设计深化和工坊角色视图提交仅限当轮个人订阅，未授权充值、团队积分、仓库、漫画原件或账号信息外传。旧场景服务授权已失效 | [角色预检](../../.agents/skills/magiclomix-modeling/SKILL.md) |
| PM-28 个人额度（历史） | 2026-12-27 工坊 H3.5 个人积分仅限当轮含发头部与全身各一次，均已用完。旧场景订阅核验仅作历史记录 | [角色预检](../../.agents/skills/magiclomix-modeling/SKILL.md) |
| PM-28 三岩联调（历史） | 制作人依主策划和场景岗复算，将 `2578558` 的三岩中心和凸轮廓沿 +Y 平移 40 厘米一次，保留 X、高度和玩法边界。定点 L(−280,−315)、C(−50,−390)、R(260,−325)。按修订后坐标直接落位，不二次偏移 | [机位与空间](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md) · [玩法](../design/GD-06.md) |
| PM-28 样件放行（历史） | 当轮工坊头身及旧场景网格曾用于试绑和空间验证，旧场景已停用。工坊头部与整身各一次已用完。保留原件，另存修整。动作联调用 C 护手、B 支撑与回架、JumpB 蹬伸，正式采用等同版实机核验 | [角色](../art/ART-17.md) · [后山](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) · [动作对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/BACK_C.md) |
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
| PM-28 青衣锁形 | 制作人据主美复核与 TA 同姿读回锁定 `cb020d9`，右衩后摆与靴口修形各执行一次。保留 QY_01、双手与 39 键。启用 63 段清单，含横跑 2 段和近绕 4 段。演练标记 rehearsal 只验证装配，成品用 release。贴图在常规入口复查，不靠关闭流送验收 | [网格](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/README.md) · [绑定和动作](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Body04.md) · [局部试烘](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake03/README.md) |
| PM-28 整身烘焙与近绕 | 制作人按主美和 TA 复核放行 UV05 双 2K 三槽整身实烘。左带尾试用 0.50 档局部法线响应，不加自发光。保留 UE08 光照和地面。准入 Shift02、Join02 与崩击原机位预热，成衣再核动作、画面与时序 | [带尾](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Bake03.md) · [整身复排](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/UV05.md) · [脚步](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/SHIFT.md) · [崩击](../../Handoff/VFX03/B4/README.md) |
| PM-28 实色合样与木桩 | 月夜曝光与场地不动。制作人按主美、角色、TA 复核准入三槽合样。仅用实际流送判断主关首屏。主美、场景、特效与客户端复验木桩，保留 UE08 原 35 个资产，加一件受控遮挡材质。自由视角持续遮身后，背向挥空和受阻闪避保留淡化。转锁、实际命中与复位时核对原槽 | [CL05 临时合样](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/CL05.md) · [月夜清单](../../Handoff/ENV03/VeilD/Moonlit.sha256) · [材质记录](../../Handoff/ENV03/VeilD/README.md) |
| PM-28 青衣正式选择 | 保留 `066fb1e` CL05 的 74 包原色与带尾 0.50 响应。P2 试色的改善不足且推高亮部，未采用。TA `bbbf1f0` 交正式包，`4cb6215` 固定清单 LF。制作人按同一候选重验画面、动作、教学与性能 | [正式回执](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.json) · [实物清单](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.sha256) · [试色](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/CL05P2.md) |
| PM-28 入口证据 | 同构建分记有渲染的编辑器默认地图 Play 与离屏编辑器视口键鼠。前者零输入，后者只在专用 UE 实例内以标准按键复验教学，不开玩法辅助。前台条件不足不切焦，自动键鼠、回放与真人分列，不能互相代签 | [客户端](../engineering/CL-12.md) · [验收标准](../qa/M1_ACCEPTANCE.md) |
| PM-28 闪避与补练 | 闪避以按下空格时的方向为准，后续走跑独立。三拳后走远可练两招，漏做后闪仍需补做。正常吸掌只在到位时提示接招，过期退距重试。保留同帧、贴边和错过窗口的反例 | [实现与取证](../engineering/CL-12.md) · [用例](../design/GD-06.md) |
| PM-28 后颈定版 | 依据 25 张同光照和主关 22 组对应画面，采用 CL05Nape。以 `fb9c708` 的两份 LF 清单为准，仅变更 CL05 的头部底色包，保留原骨架、动作和其余材质。重建只换一张底色，不叠加临时材质试色 | [源图](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Nape/README.md) · [同光复核](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/README.md) · [回执](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.json) |
| PM-28 空中首拳退修 | 空中近距挥拳须同时修正画面和实际终点姿势。保留空中下身与前冲上限、原判定时刻、初筛、掌面或至少两指实触要求，沿途扫过不记伤害。旧 d108 穿桩样本保留为反例，新姿势按实触复测。不得为通过旧计数保留穿模 | [GD-06](../design/GD-06.md) · [进度](PROGRESS_LOG.md) |
| PM-28 青衣近景退回 | 用户指出工程近景与工坊原件观感差距明显。主美复审未通过，制作人撤回 `300cb12` 的静态审形放行。保留青衣 v01 及现有模型和绑定供对照。角色近景须重新验收 | [复盘](PROGRESS_LOG.md#pm28-face) · [交付入口](../../Handoff/M1/README.md) |
| PM-28 全项目视觉验收 | 2026-12-28 用户确认各章节均以对应版本的用户确认概念稿为最高视觉验收标准。主美逐阶段直接对照，核心视觉偏差必须退修。重要角色和核心场景由制作人亲自复核对照后放行。技术通过不能抵消视觉偏差，改变方向由用户决定 | [视觉验收与放行](../art/ART_PIPELINE.md#视觉验收与放行) · [主美](../../.codex/agents/art-director.toml) · [制作人](../../.codex/agents/producer.toml) |
| ART-30 青衣局部返修 | 用户认可 MagicLomix 全身原模方向，保留原头、五官比例与神态、发型、身材和服装。以青衣 v01 为准，仅修鬓发串色、面颊折痕、眉眼与唇角，用户于 2026-12-28 终审通过 `7b22624` 的 Blender 静态面部精修。禁重生成、换头和全脸抹平。保留原件与现用依赖，清理本轮中间稿。本轮不启动 Persistent，不进入绑定、动作和 UE | [全身原件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Full_v01/Received/original.glb) · [验收记录](PROGRESS_LOG.md#art30-face) · [任务](TASKS.md) |
| PM-28 美术验收权限 | 用户确认仅在非 Persistent 模式增加自动返修上限和分级审核，Persistent 沿用制作人阶段放行权 | [视觉验收与放行](../art/ART_PIPELINE.md#视觉验收与放行) |
| ART-30 角色局部精修 | 用户认可将原件审形、分层诊断、局部保护与同光复核纳入通用流程。操作和脚本由项目技能维护，青衣参数仅作案例，审批权限及返修次数不变 | [流程](../art/ART_PIPELINE.md#ai-生成角色原件审查与局部精修) · [技能](../../.agents/skills/blender-character-refinement/SKILL.md) |
| PM-23 渲染 TA 入职 | 用户批准设立第 10 岗渲染技术美术并创建独立对话，等待主美在已授权范围内明确调度。本次不派单、不启动试制、不移交现有共享材质 | [员工名册](../../AGENTS.md#员工名册) · [渲染 TA](../../.codex/agents/rendering-technical-artist.toml) · [主美](../../.codex/agents/art-director.toml) |
| PM-28 后山 B | 用户确认 ART-31「山腰月夜」五图和完整可探索场景，跳过灰盒，直接制作。训练净空和探索通行在正式场景中验证。制作人与主美各派一名监控子 Agent，阶段成果经各自对话反馈。保留 C 稿与旧 UE 版本。回访、休闲和连招扩展只预留，不新增系统 | [确认稿](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) · [任务](TASKS.md) |
| PM-28 青衣绑定适配 | 用户同意由现有正式岗位分阶段处理下巴和衣物变形。主美首批调度 TA-11 与 ART-32，独立验证原生 Chaos Cloth，保留纯蒙皮回退。本轮不用临时制作人员，不启动 Persistent。保留静态终审造型、现用骨架、动作和 UE 包，不改场景、共享资产及用户美术资产库 | [交接与复验](TASKS.md#青衣绑定与衣物交接) |
| PM-28 后山 UE 原生重制 | 用户授权主美重制完整可探索后山，沿用 ART-31 五图、青衣方向、12 米训练净空、单活动靶和战斗体验。旧版保留，旧画面仅供比较。场景来源现统一按 ART-37。使用全新 UE 5.8.4 地图、独立 Blender 源件及许可可追溯的本地或开放素材，不付费、不用他人游戏资产、不上传项目。本轮仅正式岗位分工，不启轮询或 Persistent。未授权切换默认版本 | [交接](TASKS.md#后山原生重制交接) · [验收](../qa/M1_ACCEPTANCE.md) |
| ART-34 / ART-36 并行优化 | 用户授权主美安排两名只读监督，分别跟进动作和场景，由正式岗位制作独立试玩候选。优先改善跑姿与形变、月夜山林观感，复核性能和垃圾回收。“三倍”表达期望大幅提升，以同条件实物和测量说明差异，不作为数值承诺。保留 Veil 和原工程入口 | [交接](TASKS.md#veil-双线优化交接) |
| ART-37 全项目场景来源 | 用户决定全项目停用 AGE Studio / Genesis。所有章节、关卡、试件和复用资产均不得使用该工具链及直接或间接衍生的工程、脚本、地图、模型、材质、贴图或数据。历史文件保留溯源。采用 UE 原生工具、独立制作及使用权和来源可追溯的资产，复用前核依赖和许可。角色工具选型不变 | [场景流程](../art/ENVIRONMENT_PIPELINE.md) · [阶段验收](ROADMAP.md) |
| ART-38 美术资产库 | 主美随阶段交付更新固定入口，同一资产最多展示当前版和直接上一版，确认稿另作审阅依据。保留收藏、批注及必要源件、证据和回退。验证新版后按引用清理库内无用过程文件、重复媒体和可再生缓存，记录释放量及暂留原因 | [任务](TASKS.md#当前工作) · [交付与清理](../../AGENTS.md#派单与交接) |
| ART-39 后山树林样板 | 用户认可第三轮精修并授权子 Agent 执行。保留 ART-31 五图与布局，以自然枝叶、移动稳定和 Veil 性能为目标。优先使用现有、许可可核的免费资源。先交独立 UE 树林样板，用户确认后再推广至全场。安装、付费、改变工具选型或渲染基线另请示 | [样板范围](TASKS.md#art-39-树林样板) · [原生场景流程](../art/ENVIRONMENT_PIPELINE.md) |
| UI 岗位增设 | 用户批准新增 11 岗 UI/UX 设计师和 12 岗 UE UI 工程师，分别由主美与客户端协调，并建立正式对话。主策划定义规则，客户端保留存读档、加载及最终集成职责。本次为入职，未转移现有 HUD 写权或启动界面制作 | [员工名册](../../AGENTS.md#员工名册) · [管理与交接](../../.codex/agents/producer.toml) |
| 13 岗道具美术 | 用户批准主美提出的单岗增员，由制作人派单，主美按确认稿审形。独立三维道具由 13 岗负责。仅设岗入职，未移交现有资产或批准制作、生成及费用。M1 活动木桩、M2 黑色古戒均为后续建议 | [岗位配置](../../.codex/agents/prop-artist.toml) · [道具交接](../art/ART_PIPELINE.md#角色与道具概念图) |
| 美术资产独立分支 | 用户决定每项美术资产改动由执行岗位自行建独立分支。有明确前后依赖时按实际采用的上游版本接续，避免在旧资产上无效优化。主美监控并向用户报告。本次授权 13 岗先试制 PROP-01，待用户看初版 | [美术流程](../art/ART_PIPELINE.md#美术资产分支与依赖) · [当前工作](TASKS.md#当前工作) |
| 启动主界面与双层地图 | 用户选择地图方案 C。启动主界面保留「开始游戏」入口，当前暂缓从剧情起点开局的功能。进入游戏后，世界地图展示第一章各关及其关系，选择关卡后可查看该关的区域地图。未解锁区域用黑雾遮挡。当前可玩内容为乌坦城 1-3 萧家后山修炼。此选择只确认地图层级 | [第一关小节与后续关卡](ROADMAP.md) |
| UI 视觉评审 | 用户明确否决现有战斗 HUD、教学提示、暂停菜单和加载界面，四项均不通过。主美先单独提交游戏启动主界面概念稿，经用户审核通过后再派员工制作 | [ART-42](TASKS.md#当前工作) |
| 启动主界面前期定稿 | 用户确认 ART-42「乌坦夜色」`8ecb21e` 用于前期启动主界面，后续可随关卡创作迭代。当前依此稿制作，保留「开始游戏」灰显，暂不实现新开局。此确认不含地图、战斗 HUD、教学提示、暂停或加载界面 | [主美确认稿索引](../art/ART_DIRECTION.md) · [UX-02](TASKS.md#当前工作) |
| 第一章策划并行 | 用户批准增设 14 岗关卡策划、15 岗数值策划，建立正式对话并归入 Doupo_策划组。主策划保留在核心层。制作人派发第一章六关的玩法、地图、数值与美术需求，主策划复核并向用户统一反馈。设计提案不自动转为制作授权 | [员工名册](../../AGENTS.md#员工名册) · [交接](TASKS.md#第一章策划交接) |
| 第一章策划返修 | 用户认可主策划的跨关建议。区域内步行折返，可查历史地图，首版不做跨区即时传送。成人礼徒手，萧宁在可受控窗口可拉，2-3 习尺后对大型目标由玩家突进。受控空战下单火强化与双火蓄力择用，3-3 首次实中且空战获胜才常驻解锁。6-1 至 6-2 连续生存、破罩、越界，未越界失败重回压制起点，保留云棱死亡结果。后山自由修炼，五步仅供内部回归，不作隐性门槛。剧情 1-3 转成人礼的具体条件另定 | [策划返修与交接](TASKS.md#第一章策划交接) |
| 战斗界面与教学调整 | 用户要求战斗 HUD 显示生命、斗气两条进度，斗技区能随技能增加扩展。战斗中取消教学文字、步骤、按键指引及推荐接招高亮。键位说明只放在「设置 → 键位设置」。现阶段暂不做带提示的教学关卡。GD-06 及原试玩的五步提示按历史版本记录，后续策划与验收按本决定对齐。保留后山练习用途，剧情授技与通关判定另核。具体槽位和地图按键仍属提案 | [ART-43、ART-44](TASKS.md#当前工作) |
| 战斗 HUD 与药品入口 | 用户认可 ART-43 第二稿及补充的药品和背包方案。左下生命与斗气，右侧四向斗技，右下预留特殊能力。左侧四向消耗品按住 Q 选择、松开使用。B 或暂停菜单进入背包，可查看和配置药品及丹药。地图按键另审。第一关只合入设计依据，暂未替换试玩 HUD | [战斗界面与背包](../art/ART_DIRECTION.md#战斗界面与背包) |
| 纳戒与储物容量 | 用户要求纳戒承担背包储物功能，品阶越高容量越大。委托 13 岗重新设计数款初级纳戒，包含萧炎古戒，各有独立模型。首批按三款通用戒与一款剧情古戒试制。造型、剧情身份和容量配置分开，预留后续品阶。古戒具体品阶、容量数值及替换佩戴方案待定 | [ART-46 / PROP-02](TASKS.md#当前工作) |
| 16 岗剧情策划 | 用户批准设岗并将正式对话归入 Doupo_策划组。16 岗负责剧情内容，02 岗复核操作与进度并统一汇报。本次仅入职待命，NAR-01 只登记负责人。后山情境引导仍在探讨，旧五步和新的练习提案均未定为通关条件 | [员工名册](../../AGENTS.md#员工名册) · [岗位配置](../../.codex/agents/narrative-designer.toml) |
| 乌坦城剧本与纳戒数值 | 用户随后批准 NAR-01 与 BAL-01 并行开工。纳戒即背包，按品阶扩容，容量和药效由数值策划提案。剧情策划完成后直接通知用户审核，主策划复核并汇总。古戒品阶、后山情境引导、按键呈现和赴礼条件仍待用户确认 | [第一章策划交接](TASKS.md#第一章策划交接) |
| 萧炎骨架与动作首轮样板 | 用户批准主美调度现有五岗并安排一名只读监督。后山同一青衣角色依次对照现状、只改动作、再试程序分帧位移。仅升级制作副本，保留运行骨架、全部距离档和既有战斗规则。扩骨、删档与正式替换另审。独立试制，不启动 Persistent，不增岗、不付费、不外传、不合入或推送，不改原试玩及资产库 | [ART-47 分工与验收](TASKS.md#萧炎动作样板交接) |
| 玄重尺独立造型 | 用户要求沿用纳戒首稿流程。核实 `52d11f4` 由 13 岗直接设计，授权同岗制作三款原创玄重尺三维小样，主美审形后交用户选型。仅拆出独立造型，不启动 ART-03、TA-03 或其他道具，不改既有资产、角色、绑定、动作、引擎或资产库。不新增人员，不启动 Persistent，不付费、外传、合入或推送 | [PROP-03](TASKS.md#当前工作) |
