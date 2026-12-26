# 萧家后山 · 修炼场 · 月夜

第一章第 1 关 1-3 后山修炼。**2026-12-27 用户选定 C「月下独练」v01 为 M1 视觉基准。** 保留弯月、冷蓝林地、远山云雾与山下萧家暖灯。A、B 仅作备选留档。M1 样板已接入主工程，最终实机表现待用户确认。

## M1 · 实机试制

| 检查项 | 资料和范围 |
| --- | --- |
| 布局与灰盒 | [ENV-01 俯视图](../../../Handoff/ENV01/Plan.png)和独立导入用于核对场地和障碍物。原灰盒中的固定桩不进入玩法地图 |
| 主美确认依据 | [ART-25 出生、牵引与木靶结构](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/ART25/README.md)沿用 C 稿。演示镜头与战斗镜头分别评审 |
| 场景制作 | [ENV-02](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/README.md)保留后山工作图、布景、贴图、材质与重建流程。沿用 AGE 布局依据，在本地制作月夜，未追加 Genesis 云端任务 |
| 玩法与视觉 | 主工程使用 `L_Training` 加载一个 `L_Moonlit` 环境层。人物、活动木桩和技能在运行时出现。[主美 R16 复核](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/ART25/R16.md)与[集成实拍](../../../Handoff/M1/README.md)分开留档 |

## 交付版的同机位对照

| 视觉与构图依据 | 既有 AGE 灰盒按交付镜头复拍 | UE 交付镜头 |
| --- | --- | --- |
| ![确认稿 C](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png) | ![出生时的空间关系](../../../Handoff/M1/BlockoutA.png) | ![5.5 米出生](../../../Handoff/M1/Court.png) |
| ![拉近设计板](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/ART25/HillCourt_B220_v01.png) | ![拉近后的空间关系](../../../Handoff/M1/BlockoutB.png) | ![2.2 米拉近](../../../Handoff/M1/Court220.png) |

中、右两列取 R16 无锁定机位，左列保留选稿和原构图研究。C 稿未标定，B220 研究采用早期长臂镜头。UE 里肩偏为 100 厘米，自由臂缩至 320 厘米，出生时仍让青衣靠左。木靶与中岩重叠，靠绳圈明度和背光分离。拉近时偏航由 −104° 转到 −139.78°，木桩与人物肩部错开，远处屋檐和月牙离开画面。三岩、圆场与活动木靶的尺寸依据未改。胶囊只表示角色占地。

[拖动回看页内的分界线](../../../Handoff/M1/index.html#views) · [复拍参数与复现步骤](../../../Handoff/M1/Verification.md#出生与拉近的同机位对照) · [两机位投影](../../../Handoff/M1/Views.json)

## ART-24 · 玩家视角风格提案 v01

2026-12-27 主美交付三稿。以青衣 v01 和 ENV-01 出生图为图像参考，用 imagegen 绘制。三稿沿用左侧人物、中央木靶、后方三岩与右侧萧家屋檐。木滑座、红绳和拖痕为牵引玩法设计提案。人物姿势及背景有变化，未标定相机，不能代替同机位实机对照。

| 稿件 | 漫画依据（第 001–020 话 PDF）与设计取舍 |
| --- | --- |
| [A 金叶晨曦](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_A_v01.png) | P64 金叶树延伸为晨雾山谷，青衣与暖地分离清楚。墓地与修炼场分开表现。 |
| [B 晴昼青林](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_B_v01.png) | P173 青绿林地与晴空。靶后树干需错开，避免轮廓相连。 |
| [C 月下独练](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png) | P226、228 练功与弯月，增加山下灯火。用户已确认，需复核暗部青衣与青绿斗气的区分。 |

三图已释放。当时的交付不含玩法。本轮补充的 A/B 机位、布局和实机对照见上文。

## 现有证据

| [ART-15 构图草稿](../ART-15.md#第一关镜头) | [ART-10 空间灰盒](../ART-10.md) |
| --- | --- |
| ![后山早期构图，仅参考空间关系](../../../SourceArt/Environments/XiaoFamily/ART15/HillCourt_Composition_Draft.png) | ![后山圆场、木桩及三岩试摆](../../../SourceArt/Environments/XiaoFamily/ART10/HillCourt.png) |
| 只参考松树、屋檐与木靶的空间关系。人物白衣版已废弃，晨光和固定桩均未定稿。 | 12 米圆场仅供试摆。独立工程验证了网格和材质导入，未验证正式灯光、植被或战斗镜头。 |

两图用途和机位不同，不能直接作为还原度对照。[ENV-01 俯视布局与四机位](../../../Handoff/ENV01/README.md)为 Blender 检查资料。旧客户端白模已在 CL-10 清理，[CL-07](../../engineering/CL-07.md) 仅供复盘。

## ART-24 启动时的评审要求（留档）

| 制作人启动后要补的资料 | 可沿用的依据 | 主美与接手岗位要核对的内容 |
| --- | --- | --- |
| 主概念图细化 | C「月下独练」v01，漫画取样见 [ART-15](../ART-15.md) | 按月夜基准细化林地层次、主光与靶的材质，核对青衣暗部和技能可读性 |
| [出生机位 A](../../../Handoff/ENV01/A.png) 的玩家视角稿 | 放入青衣少年等高剪影，可兼作主概念图 | 从越肩视角能找到训练靶，远景屋檐与树干不抢焦点 |
| [近身机位 B](../../../Handoff/ENV01/B.png) 的战斗视角稿 | 对照[训练规格](../../design/GD-06.md)和[特效样例](../../../Handoff/VFX01/README.md) | 靶拉近后仍能看清底座、拖痕、拳面和爆点。不能靠特效掩盖拳靶间隙 |
| [布局与拆件标注](../../../Handoff/ENV01/Plan.png) | 地形、木靶、岩石和留空区 | 场景美术标注遮挡、复用模块与材质，主策划核对尺度，客户端核碰撞与相机 |

## 下一次交接

沿用[场景概念图规范](../ART_PIPELINE.md#场景概念图)。主美先登记确认图号、适用机位与待改项。场景美术沿用本页方法复拍同机位灰盒与实机，主美审视觉、TA 核材质与性能、客户端验近身遮挡。若复用后山制作其他时段，保留地形出处并单列灯光和物件差异。排期与当前编辑人见[任务清单](../../project/TASKS.md)。
