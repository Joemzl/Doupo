# 萧家后山修炼 · 主美对照

第一章第 1 关 1-3 · ART-27 · [返回 M1](../README.md) · [验收单](../../../docs/qa/M1_ACCEPTANCE.md)

**确认稿通过，试绑可动性通过，正式同版视觉未验。** [ART-24 用户决定](../../../docs/project/DECISIONS.md)覆盖青衣 v01 和 C「月下独练」v01。下列图直引原件，左右按人物自身，动态帧从 0 计。跨岗文件在集成分支复核。

## 萧炎 · 少年期 · 青衣

| 用户确认稿 | ART-27 前置设计 · 65a8a89 | 试绑前 · 自然姿与 A 姿 |
| --- | --- | --- |
| ![青衣 v01](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) | ![同姿四向](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/XiaoYan_Teen_QingYi_Full_ART27_v01.png) | ![试绑前自然姿](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/01_Front_Base.png) |
| [眉眼、发束、青绿衣身与左带尾](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) | [四路原图和结构](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/README.md) · [头部](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/XiaoYan_Teen_QingYi_Head_ART27_v01.png) | [自然姿六向](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views.png) · [A 姿六向](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/FitA/Views.png) · [越肩](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/FitA/Camera.png) |

[两姿装配](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/README.md)采用修形头 `fbd4881` 与全身 `603bb1d`。首绑用 `c902ffd` A 姿 → TA `65af085`。[FitA 双机位原速](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/FitA/FitA.mp4) 24 fps，[帧表](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/FitA/cuts.csv) 中前跑 f87–118、首次右闪 f305–316，[问题图](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/FitA/Issues.jpg) 按动作秒另采。可动性放行依据为 [B03f](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Stage4.md) 与 [Hem05 三场复拍](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/HEM05.md)，后续沿用 [Bake05 双图集](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake05/README.md)。

### 试绑后修整

同一行在同灯、同姿与同机位下看前后变化，各行来自不同阶段的 Blender 局部对照。[试穿 B 的 UE 眼部](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/WearProof/Eyes.mp4) 与 [俯仰](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/WearProof/Neck.mp4) 分开看，见[原片说明](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/WearProof/README.md)。

| 检查 | 修前 | 修后 | 复核范围 |
| --- | --- | --- | --- |
| 高领 · 左转 45° 叠低头 20° | ![高领 · 左转 45° 叠低头 20°修前](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/CollarStudy/02_LeftDown_1Before.png) | ![高领 · 左转 45° 叠低头 20°修后](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/CollarStudy/02_LeftDown_2After.png) | [首绑纠正试验](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/CollarStudy/README.md) 32 对接触降到 0，仅此姿。 |
| 闭眼 · E042 | ![闭眼 · E042修前](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/FaceP1/Before_E042_Lit.png) | ![闭眼 · E042修后](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/FaceP1/After_E042_Lit.png) | [FaceP1](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/FaceP1/README.md) 沿用头骨相机、21°、30 Hz 帧号，核睑缘和颈色。 |
| 右衩 · Step30 f315 | ![右衩 · Step30 f315修前](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/Before_315.png) | ![右衩 · Step30 f315修后](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/After_315.png) | [Body04](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/README.md) 30° 局部近拍，右裤背面命中 986 → 0。另查 [f76 前](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/Before_76.png) / [后](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/After_76.png)。 |

## 月下独练 · 固定机位

[确认稿 C](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png) 定冷月、云山、古树与暖窗。[ART-27 布局](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md) 取 `03116a6`，三岩已含一次 +Y 40 cm。下表按行看 550、220、170 cm，同一列采用同一机位规则。场景列不含玩家，保留各阶段原曝光。

| 站位 | 玩家概念 | [本轮 Genesis A01 空间灰盒](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.md) | [UE01 首包同眼位](../../ENV03/UE01/RHI.md) | [UE08 调整后自由眼位](../../ENV03/UE08/README.md) |
| --- | --- | --- | --- | --- |
| A 出生 | ![A 设计](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_A_v01.png) | ![A 原生灰盒](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/A.png) | ![A 首包](../../ENV03/UE01/Shots/A.png) | ![A UE08](../../ENV03/UE08/Shots/ProposedA.png) |
| B220 牵引停桩 | ![B220 设计](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_B220_v01.png) | ![B220 原生灰盒](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/B220.png) | ![B220 首包](../../ENV03/UE01/Shots/B220.png) | ![B220 UE08](../../ENV03/UE08/Shots/ProposedB220.png) |
| B170 前冲后 | ![B170 设计](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/HillCourt_Moonlit_ART27_B170_v01.png) | ![B170 原生灰盒](../../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/B170.png) | ![B170 首包](../../ENV03/UE01/Shots/B170.png) | ![B170 UE08](../../ENV03/UE08/Shots/ProposedB170.png) |

- **原始对位**　设计图只看构图。A01 `1e82f7a` 与 [UE01](../../ENV03/UE01/Shots/eyes.json) 水平 68°，A / B220 眼位 (45, 815.74, 286.12)，B170 的 Y 为 765.74。旧 ENV-01 灰盒只留历史。
- **调整后**　[UE08 机位表](../../ENV03/UE08/eyes.json) 水平 83.9331°，A / B220 眼位 (85, 767.23, 244.03)，B170 的 Y 为 717.23。两组均为厘米，偏航 −90°、俯仰 −14°。看中岩与桩顶分离、绳面尺度和远山分层。主关另有近距侧偏和锁定跟随。

## 主关试装 · Bake05B

`d4fd5aa` · [CL05](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/CL05.md) `066fb1e` · [角色 74 包](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/CL05.sha256) · [环境 36 包](../../ENV03/VeilD/Moonlit.sha256) · `release=0`。固定步 30 Hz，1280×720，水平 83.9329°。试装原件在制作人指定的 `Saved/W/CL-12/Saved/CL12/Bake05B/`，按[关键帧索引](Bake05B.tsv)的 file 打开，核 PNG 摘要与同名场次的 .txt、.log。texture_frame0 取该帧或之前最近一次流送记录。未随仓库复制本地试装帧。

| 场次 | 原帧 | 读图结论 |
| --- | --- | --- |
| Run `31bd3ae6` | f15 出生、f87/104/125 三拳、f145 后闪、f172/175 牵引、f189/290 崩 | 首屏青绿、冷蓝发束与金带可分。保留 P2，二拳腰侧和崩时带尾中段压暗。f175/189 锁定时桩 Y=96，较固定图偏 −34 cm。 |
| Turn `0cfdb459` | f29 背、f59/119 侧向、f74/89/104 正面附近，f224/239/254/269 距靶 210 cm | 环绕中发领、交襟和袖口可辨，受光正脸偏淡。人物朝向不变，肩偏 85 cm，机位偏航不能当头部转角。 |
| Six `f3c4989a` | 第 22–24 轮依次为 A、B220、B170。自由 / 锁定 f1229/1258、f1289/1318、f1349/1378 | 六帧均为 Idle。自由偏航 −90°、−109.85°、−113.11°，锁定 −90°、−110.21°、−113.54°。人靶分开，实触看 Run。 |

## 原版定妆接片

制作人已选原版 `066fb1e`（清单 `17f3ef32…`，Cloth `ebc41b92…`，源件 `f553785`），排除 P2 试件。下表的旧照仅定位取景。新照须核实际发布清单、灯组、姿势、机位和原图摘要，再按人物左右配对。

| 视角 | 试绑前同组原片 | 原版定妆 |
| --- | --- | --- |
| 正 / 背 | [正](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/01_Front_Base.png) · [背](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/06_Back_Base.png) | 待收头部与全身，核发尖、肩线、腰背 |
| 左 / 右 38° | [左](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/02_Left38_Base.png) · [右](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/03_Right38_Base.png) | 待收双角度，核远眼、半闭、全闭、复开 |
| 左 / 右 90° | [左](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/04_Left_Base.png) · [右](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/05_Right_Base.png) | 待收双侧，核颏下、右颈、发领间隙 |
| 越肩 | [后发与领袖](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/08_Shoulder_Base.png) | 待收实际越肩，单列眼位和视场 |

客户端另交普通入口 A / B 自由与锁定、真实流送和原速跑停、跳落、闪避、三拳、牵引接崩与中断。主美在本页并排核同版原帧，标机位、轮次与遗留项。
