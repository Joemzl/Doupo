# 萧家后山 · 修炼场 · 月夜

## 本轮制作 · UE 原生后山

沿用下列五图的视觉意图与玩法尺度。由空白地图从零制作完整可探索山林，不另做灰盒。先核实素材来源、许可范围、可再分发条件和外部依赖，再决定能否引入并入库。使用独立源件制作有地势起伏的山径、古树根系、溪潭河床和山下院落，训练区保持平整可用。水深、岸线、落差、植被疏密、地表磨损和建筑落地关系要能经受近看、转身与往返。

旧 ENV-03、ENV-04、R2 及更早的 Genesis 产物仅保留历史版本。不得调用原工具、复用其工程、脚本、数据、模型、材质、贴图、地图、旧桩或间接衍生件。仅旧画面可供判断差距。核对[资产交接与隔离](../../project/TASKS.md#后山原生重制交接)，在 UE 玩家原帧中按各图用途验收。

## ART-31 · 山腰月夜 B（当前确认稿）

第一章第 1 关 1-3。按[主视角](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/01_Valley.png)验冷月、古树、单桩、远山雾层与山下萧家暖灯。桩绳磨损、土面擦痕和旧树疤要轻微自然，打散规则弧痕。按[布局](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/02_Layout.png)验左侧古树溪潭、中央练功场、右侧草地和来路。按[水边](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/03_Pool.png)验小跌水、浅潭、歇脚石和绕树回场小径，水线留在训练区外。[反向](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/04_Trail.png)只核来路和草地视线，[夜色](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/05_Lighting.png)只核月光、雾层与院落灯色。

五图共同描述同一片小型可探索山林。直接在正式场景核对尺度、水流坡向、碰撞、视野和[训练净空](../../design/GD-06.md)。按[本轮任务](../../project/TASKS.md)交同版 UE 机位。旧 ART-24 晴昼 B 与本轮无关，原 C「月下独练」及 UE 实物保留作历史对照。

## 历史 ART-24 · 玩家视角风格提案 v01

2026-12-27 主美交付三稿。以青衣 v01 和 ENV-01 出生图为图像参考，用 imagegen 绘制。三稿沿用左侧人物、中央木靶、后方三岩与右侧萧家屋檐。木滑座、红绳和拖痕为牵引玩法设计提案。人物姿势及背景有变化，未标定相机，不能代替同机位实机对照。

| 稿件 | 漫画依据（第 001–020 话 PDF）与设计取舍 |
| --- | --- |
| [A 金叶晨曦](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_A_v01.png) | P64 金叶树延伸为晨雾山谷，青衣与暖地分离清楚。墓地与修炼场分开表现。 |
| [B 晴昼青林](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_B_v01.png) | P173 青绿林地与晴空。靶后树干需错开，避免轮廓相连。 |
| [C 月下独练](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png) | P226、228 练功与弯月，增加山下灯火。用户已确认，需复核暗部青衣与青绿斗气的区分。 |

三图已释放。主美已按 C 稿交付[玩家机位与拆件](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md)。[旧版 Genesis A01](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.md)由场景美术交付并独立重开，TA 和客户端复核空间。近身可读性与最终灯光须在 UE 验证。

## 现有证据

| [ART-15 构图草稿](../ART-15.md#第一关镜头) | [ART-10 空间灰盒](../ART-10.md) |
| --- | --- |
| ![后山早期构图，仅参考空间关系](../../../SourceArt/Environments/XiaoFamily/ART15/HillCourt_Composition_Draft.png) | ![后山圆场、木桩及三岩试摆](../../../SourceArt/Environments/XiaoFamily/ART10/HillCourt.png) |
| 只参考松树、屋檐与木靶的空间关系。人物白衣版已废弃，晨光和固定桩均未定稿。 | 12 米圆场仅供试摆。独立工程验证了网格和材质导入，未验证正式灯光、植被或战斗镜头。 |

两图用途和机位不同，不能直接作为还原度对照。[ENV-01 俯视布局与四机位](../../../Handoff/ENV01/README.md)为 Blender 检查资料。旧客户端白模已在 CL-10 清理，[CL-07](../../engineering/CL-07.md) 仅供复盘。

## 历史对照 · ART-27 与 ENV-03

| 机位 | 主美设计 | Genesis 原生预览 | 实机复核重点 |
| --- | --- | --- | --- |
| 出生 550 cm | [A](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_A_v01.png) | [A01](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/A.png) | 青衣剪影、木靶与中岩分离、树冠和萧家暖灯 |
| 牵引到位 220 cm | [B220](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_B220_v01.png) | [A01](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/B220.png) | 移动靶的绳芯、滑座与斗气断开 |
| 八极崩近身 170 cm | [B170](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_B170_v01.png) | [A01](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/B170.png) | 拳靶间隙、越肩遮挡和命中侧 |
| 布局与拆件 | [俯视](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_Plan_v01.png) · [木靶](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_Post_v01.png) | [实测](../../tech-art/TA-10.md) | 按 [03116a6 布局](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/layout.json)放置三岩，已含 +Y 40 cm 修订。活动靶只放一次 |

原生预览没有角色与战斗逻辑。美术设计图用于核对造型，尺度按[训练规格](../../design/GD-06.md)和实测记录执行。

## 下一次交接

沿用[场景概念图规范](../ART_PIPELINE.md#场景概念图)。ART-33 直接对照 ART-31 确认稿、全新环境与同版玩家实机，标注机位差异和待改项。RTA-01 交受光、材质和性能证据，CL-14 验探索、战斗及视野。排期与当前编辑人见[任务清单](../../project/TASKS.md)。
