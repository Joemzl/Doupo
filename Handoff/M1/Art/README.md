# 萧家后山修炼 · 主美对照

第一章第 1 关 1-3 · [返回 M1](../README.md) · [验收单](../../../docs/qa/M1_ACCEPTANCE.md)

**本轮对照**　以 [ART-31 五图](../../../docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)为视觉依据，以 [Veil 独立试玩](../../../docs/project/PROGRESS_LOG.md#art-33-后山-veil-独立试玩候选)为实机基线。五图审阅与影片在本机 `Saved/Handoff/ART33/index.html`、`Final/Player.mp4`。按[UE 原生场景流程](../../../docs/art/ENVIRONMENT_PIPELINE.md)交接。下方旧版试装只作溯源。

**旧版 CL05Nape 近景放行已撤回。** [复盘](../../../docs/project/PROGRESS_LOG.md#pm28-face)保留原有试绑和后颈修色的复核范围。ART-30 全身原头另见 [Blender 静态面部精修记录](../../../docs/project/PROGRESS_LOG.md#art30-face)，见[五向同光对照](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART30/XiaoYan_Teen_QingYi_ART30.png)。新绑定与动作另见[本轮任务](../../../docs/project/TASKS.md#veil-双线优化交接)。下列图直引原件，左右按人物自身，动态帧从 0 计。跨岗文件在集成分支复核。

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

## 月下独练 · 历史机位对照

[旧稿 C](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png) 当时用于确定冷月、云山、古树与暖窗。[ART-27 布局](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md) 取 `03116a6`，三岩已含一次 +Y 40 cm。下表按行看 550、220、170 cm，同一列采用同一机位规则。场景列不含玩家，保留各阶段原曝光。

| 站位 | 玩家概念 | A01 历史试件 | [UE01 首包同眼位](../../ENV03/UE01/RHI.md) | [UE08 调整后自由眼位](../../ENV03/UE08/README.md) |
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

## 旧版青衣 CL05Nape · 固定白光

**旧版仅供对照，近景未通过。** [正式 74 包](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.sha256) `fb9c708` · [冷读回执](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.json) · [定妆归档](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/README.md) `58483ec` · [定版 25 张原照与机位](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/index.json)。清单 `9f9ef43e…`，衣料沿用 `ebc41b92…`，排除 P2 试件。下表均为旧版，五盏固定白光，手动 EV0，全驻留，Idle 0 秒。近脸 21°、全身 32°，皆为 1024²。

[原版 CL05 清单](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/History/CL05/Release.sha256) `17f3ef32…` · [原回执](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/History/CL05/Release.json) · [原版 25 张同光照](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05/index.json)。新旧两组逐张核过摘要、眼位、焦点、视场角和姿态。原画为视觉验收基准，试绑前自然姿用于追溯改动。

| [用户确认 v01](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) | [ART-27 头部设计](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/XiaoYan_Teen_QingYi_Head_ART27_v01.png) | [正面](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_Front.png) | [左前](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_P38.png) | [右前](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_N38.png) |
| --- | --- | --- | --- | --- |
| ![青衣](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) | ![头部四向](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/XiaoYan_Teen_QingYi_Head_ART27_v01.png) | ![正](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_Front.png) | ![左](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_P38.png) | ![右](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_N38.png) |

| 机位 | 试绑前 | 发布版近脸 | 发布版全身 | 同机位眨眼 |
| --- | --- | --- | --- | --- |
| 正面 | [自然姿](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/01_Front_Base.png) | [头发与领口](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_Front.png) | [全身](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_Front.png) | [半闭](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Half_Front.png) · [闭眼](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Closed_Front.png) · [复开](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Reopen_Front.png) |
| 人物左 38° | [自然姿](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/02_Left38_Base.png) | [头发与领口](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_P38.png) | [全身](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_P38.png) | [半闭](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Half_P38.png) · [闭眼](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Closed_P38.png) · [复开](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Reopen_P38.png) |
| 人物右 38° | [自然姿](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/03_Right38_Base.png) | [头发与领口](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_N38.png) | [全身](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_N38.png) | [半闭](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Half_N38.png) · [闭眼](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Closed_N38.png) · [复开](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Reopen_N38.png) |
| 人物左 90° | [自然姿](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/04_Left_Base.png) | [头发与领口](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_P90.png) | [全身](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_P90.png) | 未拍眨眼 |
| 人物右 90° | [自然姿](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/05_Right_Base.png) | [头发与领口](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_N90.png) | [全身](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_N90.png) | 未拍眨眼 |
| 背面 | [自然姿](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/06_Back_Base.png) | [头发与领口](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_Rear.png) | [全身](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_Rear.png) | 未拍眨眼 |

| [试绑前越肩](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/08_Shoulder_Base.png) | [发布版背面](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_Rear.png) | [右肩后方](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/OverShoulder_R.png) |
| --- | --- | --- |
| ![试绑前](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Natural/Views/08_Shoulder_Base.png) | ![全身背面](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_Rear.png) | ![越肩](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/OverShoulder_R.png) |

- **脸与造型**　双侧 38° 都能见远眼，但眉眼神态减弱、鼻口扁平，未达到 v01 的还原要求。三组全闭未见露白或虹膜残留，复开与睁眼的 SHA-256 分别相同。白光下发束高光偏亮蓝，白交领、左带尾和靴口可辨。侧照能看见古戒与胸前的空隙，绳仍相连。
- **双手**　[张手](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Grip_Open.png) → [半握](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Grip_Half.png) → [满握](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Grip_Fist.png)。双侧指节随握度收拢，满握仍有拇食指间隙。只验三档静态形状。
- **后颈**　[原版背面](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05/Head_Rear.png) → [定版背面](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_Rear.png) · [原版越肩](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05/OverShoulder_R.png) → [定版越肩](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/OverShoulder_R.png)。越肩 1920×1080，眼位 (30,113,159) cm，瞄准 (22,0,138)，水平 64°。原照 x650–685、y445–484 的棕块硬边消退，发际下仍有阴影，未见新增亮圈。白领细碎点和后腰暗褶仍在。

### 后颈与手部 · 主关原版合样旁证

下表使用上方 Bake05B 索引中的 1280×720 原帧。左上角为原点，在发际与后领之间取最大 8 连通暖色区（8 位 RGB，R−G ≥ 12 且 G−B ≥ 2），报告外框和像素数。含相邻肤色，用于估计可见范围。棕色核心另看 R−G ≥ 20。

| 取样 | 暖色区宽×高 / 像素数 | 主美判断 |
| --- | --- | --- |
| Run f0 / f15 | 9×5 / 39，9×6 / 39 | f0 左上 (495,352)，核心 4×5 内 15 像素，约占全屏 0.0016% |
| Run f87 / 104 / 125 | 4×5 / 12，5×6 / 15，3×5 / 10 | 侧身时缩小，未妨碍读拳 |
| Run f172 | 7×4 / 24 | 吸掌抬臂后仍见短暗色 |
| Six f865 / 1289 / 1349 | 5×7 / 23，7×6 / 35，7×6 / 36 | 距桩 66 / 220 / 170 cm，未扩大为整颈色带 |

**原版手部与古戒。** 客户端 `Saved/W/CL-12/Saved/CL12/Bind05/` 原速合样 `bcb2400`，30 Hz `f0485d9d` 三拳命中 f86/102/123，60 Hz `7828f5e5` f172/205/247。抽看命中前后，握拳轮廓可辨，戒绳与指隙未造成明显干扰。Six f2179–2181 由正转侧，戒轮廓随领口转入遮挡，未见脱绳。胸口在三拳中常被前臂或身体遮住，近距正侧连续摆动仍未验。

### 后颈定版 · CL05Nape

**PM-28 批准仅替换 `T_QY_05_Portrait_BaseColor.uasset`。** SHA-256 从 `cb6283f0…` 改为 `ba394ff338ab346abf4a0140ee6d6206dff2bd974d235de34acd6acf8b9b92f1`。其余 73 包不变，保留原试装 CL05 与 Bake05 源件。修前证据见原版 CL05 白光照与 Bake05B，修后见上方定妆照与下表 Neck05。

| 场次 · 修前 → 修后 | 同机位帧号（零基） | 面部底色驻留 | 复核 |
| --- | --- | --- | --- |
| Run `31bd3ae6` → `93ac846b` | 0、15、87、104、125、145、172、189、290 | 256² | 首屏 f0 原棕色核心 15 像素中仍达原阈值的为 0，亮度中位数 70 → 132（8 位）。三拳、后闪、吸掌、崩保留发下阴影。 |
| Turn `0cfdb459` → `4d7eb922` | 44、59、119、134、224、239 | 256² | 两侧发际、耳后与领缘过渡自然，未见新增亮边。 |
| Six `f3c4989a` → `35a26576` | 865、1229、1258、1289、1318、1349、1378 | 首点 512²，余下 1024² | 66 cm 贴桩及 A / B220 / B170 自由与锁定均未见原棕块。 |

客户端 `1a6118f`，30 Hz 固定步，1280×720，`release=0`。在 `Saved/W/CL-12/Saved/CL12/` 下按 [Bake05B 索引](Bake05B.tsv) 的 file 同名比对 `Bake05B/` 与 `Neck05/`。22 对原图摘要与 `Neck05/pairs.json`（SHA-256 `5cca3fff3c4545e4d1293198d3090a27bf2bd103f99350a7e83a1e6b48901c04`）相符，动作、机位、投影一致。驻留取邻近流送记录，采样点前后档位一致。

**正式主关时序未验。** 待制作人指定同版普通入口 A / B 自由与锁定、实际流送和原速跑停、跳落、闪避、三拳、牵引接崩与中断后，补主关帧号、机位和复核结论。
