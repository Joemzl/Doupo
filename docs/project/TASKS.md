# 项目任务清单

当前 **M1 萧家后山修炼** 已交付内部试玩，一名青衣萧炎、一处后山场景、一根活动木桩。[从 UE 开始](../../Handoff/M1/README.md) · [验收记录](../../Handoff/M1/Verification.md) · [进度记录](PROGRESS_LOG.md)。本轮岗位已交接并释放文件，PM-13 留给用户确认最终体验。[开发路线](ROADMAP.md)中的 M2 至 M5 暂未开工。

## 如何更新

- 本页记录当前状态。新任务沿用专业缩写加递增编号。领取任务时更新负责人和状态，交付后在最后一栏附上文件、提交或验收记录。
- 状态使用 **待开始、进行中、待验收、已完成、受阻**。受阻时写明依赖谁、需要什么。多个对话并行时只更新自己负责的行，合并前重读最新表格。
- P0 为当前优先工作，P1 为后续衔接，P2 为后续章节储备。优先级和顺序为初排，随制作人决定调整。完成项移入文末，保留编号。

## 当前工作

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| PM-13 | P0 | 制作人 | 待验收 | M1 萧家后山修炼，五步教学、补练与自由练习。等待用户体验决定 | 1422be11b9f9 · [UE 试玩](../../Handoff/M1/README.md) · [分步回看](../../Handoff/M1/index.html) · [验证与未验项](../../Handoff/M1/Verification.md) · [八岗协作](M1.md)。优先看首拳临界、连续起步、后闪和接招提示 |
| ART-23 | P0 | 主美（交接会话） | 待验收 | 统一跨章节美术制作规范，补齐场景概念图评审和交接 | [通用规范与交接模板](../art/ART_PIPELINE.md) · [后山示例](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) · 已接入 AGENTS.md、项目首页和美术索引。只整理流程，场景方向已由 ART-24 确认 |
| ART-22 | P0 | 主美（交接会话） | 待验收 | 萧炎 · 少年期 · 青衣配件，黑色古戒单次 H3.5 自动化测试 | [实测与模型](../art/ART-22.md) · 自动点击、云端成功、取回和 Blender 验孔通过。已释放测试文件。结算未知，拓扑与面数不适合直用，未接入 UE |
| ART-21 | P0 | 主美（交接会话） | 待验收 | 清理 ART-12 H3.5 腰封本机输出，复核验证所需输入 | [清理后状态](../art/ART-20.md) · H3.5 输出和专属元数据已移除，四视图匹配 4/4。保留早期 H3.1 和历史回执，未重新提交 |
| ART-20 | P0 | 主美（交接会话） | 待验收 | 核查 MagicLomix 与 AGE 的模型生成、落盘、项目归档和 UE 接入证据 | [主美交接与实测](../art/ART-20.md) · 两条链路 Blender 读回通过，AGE 灰盒有独立 UE 导入记录。工坊单件自动提交及归档见 ART-22 |
| ART-19 | P0 | 主美（交接会话） | 待验收 | 统一重要角色的时期与服装标注，整理萧炎·少年期·青衣概念稿 | [角色资产规范](../art/ART_DIRECTION.md#重要角色的时期与服装) · [第一章第 1 关概念稿 v01](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) 已归档并释放，原图校验一致，现供 ART-25、ART-26 使用 |
| ART-18 | P0 | 主美（交接会话） | 待验收 | 清理已废弃的白衣萧炎资产及专用缓存 | [清理与动作归档核验](../art/ART-18.md) · 已移除 1,122 个文件。下方 ART-08 修补法线、TA-05 迁移源已删除，旧版交接仅供复盘。青衣另按 ART-17 推进 |
| TA-08 | P1 | 技术美术（Codex） | 待验收 | 试建免费人形绑定、蒙皮与导出工具链并清理临时资源 | [工具与复测](../../Tools/TechArt/README.md) · 基于 TA-07，Blender 5.3.0 → UE 5.8.4 通用人模两种传递通过，临时目录已清理。交制作人评估，正式角色与动作未验 |
| TA-07 | P1 | 技术美术（Codex） | 待验收 | 调研免费绑定、蒙皮、动作复用与衣物工具 | [免费工具对照与本机验证](../tech-art/TA-07.md) · Blender 5.3.0 内存小样通过。第三方插件及 UE 5.8.4 实机待验。本轮青衣由 TA-09 用本地流程试制 |
| ART-17 | P0 | 主美（交接会话） | 待验收 | 萧炎 · 少年期 · 青衣（第一章第 1 关）制作方案，前置白衣版问题检查 | [方案与各阶段验收](../art/ART-17.md) · 白衣版废弃，仅供复盘。已按青衣 v01 在 ART-26、TA-09 试制。综合体验待用户确认 |
| ART-16 | P0 | 主美（交接会话） | 待验收 | 建立本地美术参考库、漫画投放目录与第一关索引 | [参考库](../../SourceArt/References/README.md) · 已验证 PDF 和分卷图片的 Git 忽略规则。原件放入后由主美按 ART-15 核对版本和页序 |
| ART-15 | P0 | 主美（交接会话） | 待验收 | 第一关乌坦城概念风格与后山镜头提案 | [七人参考与萧炎造型稿](../art/ART-15.md) · 用户已确认 v01 青衣整体造型，四视图和实机效果待验，未替换模型 |
| ART-14 | P0 | 主美（交接会话） | 待验收 | 记录用户确定的角色与场景工具分工，向相关岗位交接脚本和连接方法 | [操作入口](../art/ART_DIRECTION.md#建模工具与交接) · [八岗已回执](PROGRESS_LOG.md#art-14) · 不改变排期，自动提交见 ART-22，结算待核 |
| GD-06 | P0 | 主策划 | 待验收 | 明确单人教学、徒手战斗、闪避、吸掌接八极崩、训练靶复位与验收规格 | [GD-06 v0.1 与 16 项用例](../design/GD-06.md) · CL-07 已清理。由 [GD-07](../qa/GD-07/README.md) 与 CL-11 在主工程复验，见 [M1 交接](M1.md) |
| ART-11 | P0 | 角色美术 | 待验收 | 乌坦少年 ART-07/08 ClothShapes 副本精修，近景、全身、越肩同光对照 | [ART11 已释放，四组对照及验证](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART11/HANDOFF.md) · 待主美与制作人审阅、TA 复核动态、客户端验 UE |
| ANIM-01 | P0 | 动作设计 | 待验收 | 在 TA-05 对应绑定副本上交付自然待机、跑步、徒手直拳样例和关键帧表 | [源文件、预览、时序与实测](../../SourceArt/Characters/XiaoYan/Wutan/Animation/ANIM01/README.md) · TA-04 副本已释放，37 骨一致。TA 复核衣摆，CL-07 与主策划复验拳距和时点 |
| TA-06 | P0 | 技术美术（Codex） | 待验收 | 在 TA-04 独立副本验证垂臂、交替抬膝、摆臂和出拳，修正动态服装 | [TA06 已释放，副本、对照与眼控评估](../../SourceArt/Characters/XiaoYan/Wutan/TA/TA06/README.md) · 自备 481 点及原动作 677 点通过，UE 复用 TA-05 骨架。ANIM-01 跑步试验仍有局部相交，待主美审形、动作与 TA 复修，客户端暂用 TA-05 |
| CL-07 | P0 | 客户端 | 待验收 | 基于 CL-06 建独立后山训练白模，验证角色、训练靶移动和复位 | [历史复测记录](../engineering/CL-07.md) · CL-10 已清理旧版，仅供复盘 |
| CL-08 | P0 | UE 客户端主程 | 待验收 | 评估 Lua 与 TypeScript，选定客户端业务脚本语言并更新架构交接 | [后续派单按 TypeScript + PuerTS 分层](../engineering/CL-08.md) · C++ 保留战斗结算。UE 5.8.4 Win64 接入与打包待制作人派单验证 |
| CL-09 | P0 | UE 客户端主程 | 待验收 | 将 UE 模块和可复用规则纳入主仓库，具体玩法见 CL-11 | [主工程与验证](../engineering/README.md) · Source/Doupo、Tools/VerifyClient.ps1。Win64 DoupoEditor 编译与 Doupo.Core.CombatRules 通过。旧角色、地图和内容专用代码未接入 |
| CL-10 | P0 | UE 客户端主程 | 待验收 | 保留 CL-09 可复用代码，清理旧关卡和外部客户端 | [客户端交接](../engineering/README.md) · 已删除外部副本、迁移缓存及失效快捷方式。主工程构建与规则测试通过，后山入口见 CL-11 |
| ENV-01 | P0 | 场景美术 | 待验收 | 复核 ART-10 灰盒，交俯视布局、三机位、资产清单和独立 UE 导入检查 | [布局、四视角与 UE 导入证据](../../Handoff/ENV01/README.md) · SourceArt/Environments/ENV01/ 已释放，GD-06 v0.1 试摆，CL-07 复核近身遮挡 |
| VFX-01 | P1 | 特效设计 | 待验收 | 在独立环境验证斗气、吸掌牵引、八极崩命中样例，交触发与时长记录 | [UE 5.8 样例 v0.1、九帧与触发表](../../Handoff/VFX01/README.md) · 四资产已释放，GD-06 B4 理论复算与读回通过。主美审色及遮挡，TA 核兼容，CL-07 待验事件与帧耗 |
| GD-03 | P0 | 主策划 | 待验收 | 编写转向、连段、爆步取消、受击无敌与破韧引爆用例 | [20 项用例及记录表](../design/GD-03.md) · CL-02 可验 A–C，CL-06 接入后对照 V，D–F 待对应能力就绪。实机结果待填 |
| ART-07 | P0 | 美术（Codex） | 待验收 | 修整乌坦少年头部，提供同机位对照与低模副本 | [修复版与对照图](../art/CHARACTERS/XIAOYAN_HEAD.md) · Blender 已复查，待制作人审阅、TA-01 视口与 TA-02 动作复测 |
| ART-13 | P0 | 主美（Codex） | 待验收 | 核实 AGE 角色建模入口、实际可用模型及 UE 交接边界 | [AGE 角色试件与实测](../art/ART-13.md) · 静态 GLB 读回通过，无绑定。未发现专用图生 3D 服务，保留现有萧炎模型，待制作人验收 |
| ART-12 | P0 | 主美（交接会话） | 待验收 | 验证 MagicLomix 的 OpenAI 订阅与 Tripo H3.5 建模及计费边界 | [H3.5 回执与自动化预检](../art/ART-12.md) · 腰封手动运行成功。自动点击已由 ART-22 验证，订阅归属与扣分待账单 |
| ART-10 | P0 | 主美（Codex） | 受阻 | 验证自备四视图到 MagicLomix Tripo 建模、AGE 工作流与 Genesis 场景 | [AGE 灰盒与工坊接线](../art/ART-10.md) · AGE 已验证导出，H3.1 已有成功回执，结算来源未知。见 [ART-12](../art/ART-12.md) |
| ART-09 | P0 | 主美（Codex） | 待验收 | 只读核查 Codex 到 MagicLomix 美术工坊、AGE Studio 工作流与 Genesis 的操作路径 | [路径、实测与复跑](../art/ART-09.md) · 腰封 9 个文件校验通过，AGE 通用库为空，Genesis 会话未验。制作人验收，角色及场景美术分别接手软件内核查 |
| ART-08 | P0 | 美术（Codex） | 待验收 | 修复前襟、腋下及腰封动态变形，检查袖口与裤腿反光 | [造型对照与 170 帧复测](../../SourceArt/Characters/XiaoYan/Wutan/Art/ClothFit/HANDOFF.md) · 白衣版修补法线已按 [ART-18](../art/ART-18.md) 清理，原验收项留档 |
| TA-04 | P0 | 技术美术（Codex） | 待验收 | 配合 ART-08 修复服装变形，复核蒙皮、中间帧和引擎表现 | [整合绑定、677 点检查与 UE 对照](../tech-art/WUTAN_CLOTH.md) · 待制作人审阅。UE 已验静态姿势，正式骨骼动作混合待接入 |
| TA-05 | P0 | 技术美术（Codex） | 待验收 | 将 TA-04 绑定版导入独立 UE 工程，交付骨骼网格、物理资产、材质、纠正曲线和动作样例 | 迁移源已按 [ART-18](../art/ART-18.md) 清理 · [接入与实拍](../tech-art/TA-05.md) · `/Game/Doupo/Characters/XiaoYan/Wutan/Rig` 整目录迁移，+X 朝前，脚底 Z 0，半高 90 cm 胶囊下移 90 cm，循环 A_Wutan_Idle，A_Wutan_Check 验形变。原验收项留档，禁止沿用白衣版 |
| TA-01 | P0 | 技术美术（Codex） | 待验收 | 在 UE 视口核对乌坦少年材质、法线与比例，给出截图和修复建议 | [UE 三视角与 ART-07 同光对照](../tech-art/WUTAN_VALIDATION.md) · 待制作人审阅远眼遮挡和领口，主工程保留原版 |
| TA-02 | P0 | 技术美术（Codex） | 待验收 | 给低模工作副本绑定骨架，检查抬臂、屈肘、抬腿和出拳变形 | [首轮基线与颈部复测](../tech-art/WUTAN_VALIDATION.md) · 袖口、衣摆与腰封返修见 [TA-04](../tech-art/WUTAN_CLOTH.md) |
| CL-02 | P0 | UE 客户端主程 | 待验收 | 在白模平台中实现移动、越肩镜头、锁定、三段普攻和爆步，可对目标连续出招 | [历史回归](../engineering/CL-01.md) · CL-10 已清理地图，基础规则与测试保留在主工程 |
| CL-06 | P0 | UE 客户端主程 | 待验收 | 在旧训练场接入 TA-04 静态与 TA-05 骨骼预览，保留白模切换并复测战斗 | [历史复测记录](../engineering/CL-06.md) · 白衣版已废弃，CL-10 已清理旧客户端 |
| CL-03 | P1 | 客户端 | 待开始 | 完成格挡、跳跃、双资源、斗技、灼烧、引爆和战斗 HUD | 接 CL-02，核对 [技能规格](../design/SKILLS.md) |
| CL-04 | P1 | 客户端 | 待开始 | 完成两阶段狮王、预警、破韧与极限闪避反馈 | 接 CL-03，覆盖 [招式与转阶段](../design/BOSS/AMETHYST_LION.md) |
| CL-05 | P1 | 客户端 | 待开始 | 串联祭坛、山道、Boss 战、炼化、重生和整局重开 | 接 CL-04，复核 [关卡事件](../design/LEVELS/MOUNTAIN_TRIAL.md) |
| QA-01 | P1 | QA / 主策划 | 待开始 | 完整试玩并记录连续三局战斗时长、异火循环、招式可读性与尺度 | 接 CL-05，填写 [验收清单](../qa/ACCEPTANCE_LIST.md) |
| GD-04 | P1 | 主策划 | 待开始 | 依据试玩反馈调整战斗数值和尺寸并记录复测结论 | 接 QA-01，回写 [数值配置](../../data/combat_params.json) 和对应规格 |

## 美术与章节储备

| 编号 | 优先级 | 负责人 | 状态 | 任务与完成条件 | 依赖、下一步或交付 |
| --- | --- | --- | --- | --- | --- |
| ART-03 | P1 | 美术 | 待开始 | 设计魔兽山脉历练装、玄重尺与背带，标明通用和替换部件 | 结合 ART-02、TA-02 的修形与动作结论 |
| ART-04 | P1 | 美术 | 待开始 | 提供紫晶翼狮王常态和狂化轮廓、攻击朝向及动作参考 | 对照 [Boss 规格](../design/BOSS/AMETHYST_LION.md) |
| ART-05 | P1 | 美术 | 待开始 | 设计祭坛至平台的场景分区、地标和战斗视野 | 依据 [场景需求](../art/ENVIRONMENTS/MOUNTAIN_TRIAL.md) |
| TA-03 | P1 | TA | 待开始 | 验证持尺与背负挂点、越肩遮挡和动作关键帧 | 接 ART-03、TA-02，交付挂点说明与动作时序 |
| ART-06 | P2 | 美术 | 待开始 | 整理药老、黑色古戒、纳兰嫣然等开篇人物与道具需求 | 结合 [章节规划](../narrative/WORLDBUILDING.md) 核对出场与造型 |
| NAR-01 | P2 | 剧情 / 主策划 | 待开始 | 拆分乌坦城退婚、拜师、成人礼的互动、教学和演出 | 交付第 1 关流程与对白需求 |
| GD-05 | P2 | 主策划 | 待开始 | 明确第 1 关教学到第 2 关的能力继承，再细化第 3 关双火机制 | 见 [角色成长](../design/CHARACTER_GROWTH.md) |

## 已完成

| 编号 | 负责人 | 成果 | 依据 |
| --- | --- | --- | --- |
| PM-22 | 制作人 | 修正近距离标签取整。首拳和吸掌 3 个边界前后 5 cm 显示到厘米，17 条标签与 3 条对应指引复测。四种窗口下逐一复核自由与锁定镜头的 312 个距离标签 | [HUD 与标签用例](../../Source/Doupo/Private/Training/TrainingHUD.cpp) · [按键与距离](../../Handoff/M1/README.md) · [补拍与原帧](../../Handoff/M1/Range/README.md) |
| PM-21 | 制作人 | 30、60、120 Hz 复核 108 cm 止步和 82 cm 拳距，150 次复位，穿过原桩位、吸掌与接招边界、进程退出码 | [专项规则](../../Source/Doupo/Private/Training/TrainingBoundaryTests.cpp) · [140 cm 命中](../../Handoff/M1/Punch140.png) · [141 cm 挥空](../../Handoff/M1/Punch141.png) |
| PM-20 | 制作人 | 同一玩家连续复练，两个渲染 PIE 会话完成 20 次教学、20 次自由连招和 80 次复位。实测单场景、单桩和中断清理 | [控制器和效果](../../Source/Doupo/Private/Training/TrainingPIETests.cpp) · [逐次核验](../../Tools/QA/PM17/README.md) |
| PM-19 | 制作人 | 编辑器预览保留弯月，三盏方向光仅月光优先。窄视口分离按键、技能与消耗。320×220 抽验，400×260 起纳入常规回归 | [默认地图与多窗口](../../Tools/QA/PM17/README.md) · [编辑器首屏](../../Handoff/M1/Editor.png) |
| PM-18 | 制作人 | 30/60/120 Hz 教学断招后同轮补练、资源边界与挥空补练。双帧率留录像，失误后再打成功共 7 击 240 | [练习测试](../../Source/Doupo/Private/Training/TrainingPracticeTests.cpp) · [同轮补练](../../Handoff/M1/Practice.mp4) |
| PM-17 | 制作人 | 主工程构建、资源验证、8 项自动化、连续 PIE、专项机位与帧耗归档。双档绕岩与中断清理复测 | [复验工具](../../Tools/QA/PM17/README.md) · [27 组记录](../../Handoff/M1/Verification.json) |
| PM-16 | 制作人 | 录制环视教学、失误补练与连续复练。四段实机画面、音效时间表、校验值和分步回看已交付 | [回看](../../Handoff/M1/index.html) · [录制工具](../../Tools/QA/PM16/README.md) |
| PM-15 | 制作人 | 后山教学界面与两枚斗技图标，按战斗状态提示闪避、牵引、接招、脱困和重试 | [界面交接](../../SourceArt/UI/Training/README.md) · [接招与实拍](../../Handoff/M1/README.md) |
| PM-14 | 制作人 | 13 份环境、动作与命中音源，UE 触发及重置已验。录像按事件离线混音，真人设备听感归入 PM-13 | [音效交接](../../SourceArt/Audio/HillCourt/README.md) · [事件与音源帧号](../../Handoff/M1/Training.json) |
| CL-11 | 客户端 | 主工程的五步教学和自由练习，活动木桩、镜头、位移与结算、输入释放和复位。起步、连续左右反向仍有短滑 | [客户端联调](../engineering/CL-11.md) · [试玩指南](../../Handoff/M1/README.md) |
| TA-09 | TA | 青衣 v04 试绑、QY_01、三键形态、八段基础动作及三段方向跑动已进入主工程 | [骨架与导入](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/README.md) · [方向跑](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/Travel.md) |
| ART-26 | 角色美术 | 萧炎 · 少年期 · 青衣 v04 可编辑试制网格和形态键。全身、含发头与发组按同一版本出图。正式资产另验 | [模型与复跑](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/V04/README.md) · [14 张四向与眼区清单](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART25/Workflow/V04/manifest.json) |
| ENV-02 | 场景美术 | 月夜后山、古树、山门与木桩，独立环境层、近岩遮挡修剪与主光优先级已验 | [场景交接](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/README.md) · [AGE 尺度检查](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/Workflow/README.md) |
| ANIM-02 | 动作设计 | 青衣待机、前跑、二版三拳、三版后闪、吸掌与八极崩，补左右及后退。程序驱动位移，起跑与换向残余滑移留档 | [三拳](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/V02/README.md) · [短闪](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/V03/README.md) · [锁定移动](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/Travel/Runtime.md) |
| ART-25 | 主美 | 四向端口与木靶、月夜机位交接。复核青衣、拳桩接触、后闪、牵引重击和真实编辑器画面，阶段意见已归档 | [四向工作流](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART25/Workflow/README.md) · [主美复审](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/ART25/R16.md) |
| VFX-02 | 特效设计 | 斗气、牵引、三拳命中、八极崩与地波。30、60 Hz 各九组专项检查中断和重置清理 | [特效交接](../../Handoff/VFX02/R2/README.md) · [收束气流](../../Handoff/VFX02/R7/README.md) |
| GD-07 | 主策划 | 维护本节规则、16 项分层验收与 30/60 Hz 独立复核。规则自动化和真人体验分开记录 | [实测与反例](../qa/GD-07/R16.md) · [用例](../qa/GD-07/README.md) |
| ART-24 | 主美 | M1 后山三版概念稿已释放，用户选定 C「月下独练」v01，仅确认视觉方向 | [三稿与待验项](../art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) |
| GD-01 | 主策划 | 第一章六关总纲和关键改编决策 | [世界观与章节规划](../narrative/WORLDBUILDING.md) |
| GD-02 | 主策划 | 第 2 关战斗规格、数值及手感归档 | [战斗设计](../design/COMBAT.md) · [数值](../../data/combat_params.json) |
| ART-02 | 美术（Codex） | 检查头部、颈部与服饰，整理修形、贴图和材质问题 | [检查记录与参考图](../art/CHARACTERS/XIAOYAN_HEAD.md) |
| ART-01 | 美术 | 乌坦少年源文件整理、UE 5.8 内容工程和静态预览导入 | [资产清单与导入核验](../art/CHARACTERS/XIAOYAN.md) |
| PM-01 | 主策划 | 建立分工、任务清单、项目导航与专业文档目录 | [协作约定](../../AGENTS.md) · [项目首页](../../README.md) |
| PM-02 | 制作人 | 八个专业对话均已确认岗位与交接边界 | [分工与规则](../../AGENTS.md) · [通知记录](PROGRESS_LOG.md) |
| PM-03 | 制作人 | 角色与场景工作流调研，试点未执行 | [本机证据与复用试验](../art/WORKFLOW_RESEARCH.md) |
| PM-04 | 制作人 | M1 单人样板范围、第一关角色数与后续人力规划 | [路线](ROADMAP.md) · [验收范围](MILESTONES.md) |
| PM-05 | 制作人 | 补齐小节制作顺序，玩法设计已回执 | [小节对照表](ROADMAP.md#第一章小节制作顺序) · [同步记录](PROGRESS_LOG.md) |
| PM-06 | 制作人 | M1 首批七项均已派发并收到开工回执 | [开工记录](PROGRESS_LOG.md) |
| PM-07 | 制作人 | 筛选 M1 候选技能，完成贴图检查脚本正反例试验 | [岗位与验证建议](PM-07.md) |
| PM-08 | 制作人 | 仅在 Doupo 安装 PM-07 六项技能并校验文件、元数据和资源引用 | [项目技能目录](../../.agents/skills/) · [安装记录](PROGRESS_LOG.md) |
| PM-09 | 制作人 | 分批归档 UE 工程、项目技能、美术、场景特效和文档，校验 44 个 LFS 文件 | [本地提交范围与历史资产说明](PROGRESS_LOG.md) |
| PM-10 | 制作人 | 清理 Handoff 下 20 个 UE 缓存文件，39 个受版本控制文件无改动 | 保留[后山灰盒](../../Handoff/ENV01/README.md)与[特效样例](../../Handoff/VFX01/README.md)供复核 |
| PM-11 | 制作人 | 整理主工程回归与后山美术交付，校验 LFS 及客户端规则 | [归档记录](PROGRESS_LOG.md) · 033943e、ff96c27、09fe0ac |
| PM-12 | 制作人 | 统一分支命名与合并规范，确定第一关开发分支 `level/ch01-lv01-wutan` | [Git 分支规范](GIT_BRANCHES.md) · 六关名称及六个任务、发布和修复示例通过 Git 格式检查 |
| CL-01 | UE 客户端主程 | 确认独立工程、轻量战斗组件、输入和数值读取方案 | [客户端架构与验证记录](../engineering/CL-01.md) |
