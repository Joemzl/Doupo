# TA-09 · 萧炎 · 少年期 · 青衣 · QY_01

**M1 已接入**　使用 v04 网格、三键、QY_01、八段基础动作和三段锁定跑动。主工程用程序驱动位移，已检查三拳触桩、后闪减速、牵引、重击、眨眼、重置与换向。见[运行记录](../../../../../../Handoff/M1/Verification.md)和[动作复核](../Animation/Travel/Runtime.md)。本页保留分阶段的试绑与导入结果。

## 锁定移动增量 · 左移、右移和后退

[三包 5d9eb8f 与接入说明](Travel.md) · [UE 实拍](UE_Travel.png) · [实测与哈希](Travel.json)。原始直接混合存在滑步。补偿已接入，斜跑、停走及连续换向详见[动作复验](../Animation/Travel/Runtime.md)。

## 已接入 · V03 短闪

只取 [0eb1090 与验收记录](DodgeV03.md)，[上旧下新实机对照](DodgeV03.png)。主工程已按三段速度曲线复核后闪，217 毫秒时剩余位移为 11.98 厘米。

## 接入基准 · v04 青衣配二版三拳

基于下方 v03 和二版三拳，仅取 [v04 网格 eee3a0b](V04.md)。[月下近景](V04_Open.png) · [手眼验收](UE_QY_04.png) · [数据](v04.json)。

## v03 青衣配二版三拳

取 [三拳增量 9111711](R4.md)，其余八包沿用下方 v03 版本。[命中记录](R4.json) · [第二拳与火花位置](R4_Impact.png)。旧版数据和图表保留供回退对照。

## v03 · 网格和材质基准

[月下材质及三键网格交接](R2.md) · [实测记录](v03.json) · [月下实拍](R2_Back.png) · [手眼与动作](UE_QY_03.png)

材质 bc62c0c，网格 08e8109。沿用下方 v02 客户端协议。重建 v03 时按月下交接说明预置十个包并使用 Model/V03 下的源文件。

## v02 · 历史回退版

**进度**　首版 2caaeb3 已单独提交。本版以 [ART-26 三键源](../Model/XiaoYan_Teen_QingYi_v02.blend) 和 [ANIM-02](../Animation/XiaoYan_Teen_QingYi_ANIM02.blend) 全量导入，角色、动作及 Rig 三个目录合入同树后可直接打开源文件链接。无旧版白衣资产。来源、哈希、包清单和 8 段动作逐项结果见 [v02.json](v02.json)。UE 包路径及角色挂接方式沿用首版，整目录更新，禁止混用不同提交的 Skeleton 和 SK。

**客户端**　直接在同一 SkeletalMeshComponent 上驱动 `Fist_L`、`Fist_R`、`Blink`。0 为张开，1 为握紧或闭合，独立驱动。左右按人物自身。三拳主手依次为左、右、左，吸掌用张开右手，八极崩右手。建议蓄力阶段渐握，接触时达峰值，收招、打断与 F5 恢复 0。眨眼需单独驱动。动作包没有自动触发这三条曲线。正式驱动、特效时点和碰撞判定由 PM、客户端和主策划联调。

![UE 离屏动作与形态](UE_QY_02.png)

**动作核对**　旧截图停在 A 姿势的原因是编辑器取景未刷新组件。清理旧图后，以本页 16 张 UE 5.8.4 离屏实拍为准。00、01 看待机，02、10、11 看眼睛 0、0.5、1，03 至 09 看跑、三拳、闪避、吸掌、八极崩。12 和 13 单独握左拳、右拳，与 14 和 15 相同姿势的张手作对照。单独场景三盏定向灯、正交相机、黑底，非主工程月夜或正式游戏机位。

- 八段动画已从磁盘重载，并用 UE SkeletalMeshComponent 按 60 fps 共 502 个采样时刻比对全部 22 根骨，最大位置误差 0.083 cm 以内。隔离关卡另以 PIE 连续播放八段，不手动定位播放时间。第一拳左腕前向变化 70.98 cm，第二拳右腕 75.17 cm，根位移均为 0。待机 0.4 秒左腕 X 为 16.90 cm，第一拳 0.22 秒为 72.62 cm。取景脚本指定时间后显式刷新变换，与连续播放检查分开。
- 合批 114 件、18 种颜色、单材质、52,696 三角面、最多三骨影响。保留基础色与头发明暗分区，统一粗糙度和自发光以适配夜景。角色表面没有正式 UV 纹理或烘焙。材质亮度、暗部靴子、袖口接缝和手指关节需主美在场景核对。握拳可辨，拇指和腕部连接仍偏硬，睫毛能闭合，半闭眼是形态近似，无眼球控制。
- 带尾向外让开并平滑跟随左腿，衣摆下缘依两侧大腿配重。Blender 逐采样做 BVH 三角面相交检查，带尾与裤腿、白色下摆边与大腿裤片、戒与颈脸、卷袖与上衣四组均为 0。检查仅覆盖指定分件对，不保证所有区域、插值和混合动作均无穿插。鞋底最低约 −0.01 cm。
- 导入时 UE 提示 FBX BindPose 缺少部分变形器且相对矩阵不一致，日志确认自动重建成功。重载验证骨架、形态名、材质、动作时长和根骨缩放。新 FBX 重导应重跑验收。无物理布料，无正式 LOD。资源规模已测，主工程 30/60 FPS 帧耗、连续战斗、F5、指令中断及实际拳距未验。不要用离屏或 PIE 空场时长推算帧率。

## 本机复测

以本次 TA 工作树根为当前目录。先建立空白 `Saved/TA09/QY.uproject`（FileVersion 3，EngineAssociation 5.8），建空 Content 和 Config。不要复用已有同名包的测试工程，已有包时 ue_build.py 仅重载。输出先落入此隔离工程，验收后按路径复制 Content 下的青衣目录。

1. Blender 5.3 后台、出厂配置、禁自动执行，运行 [export.py](export.py)，在 `--` 后依次传模型和动画 .blend 路径。另先打开动画源，运行 [cloth_check.py](cloth_check.py)，在 `--` 后传模型路径。只用模型目录根下的三键版。此步骤只读源文件。
2. UnrealEditor-Cmd 仅针对 QY.uproject，启用 PythonScriptPlugin 与 EditorScriptingUtilities，以 `-run=pythonscript -nullrhi -NoShaderCompile` 和 `-script=` 加 [ue_build.py](ue_build.py) 绝对路径分别导入、重载。确认 IMPORT PASS 与 RELOAD PASS。
3. 同一工程分别用 `-RenderOffscreen -unattended -ExecutePythonScript=` 加 [capture.py](capture.py)、[playback.py](playback.py) 绝对路径。检查 component.json、played.json、cloth.json 和 verified.json。playback 要求日志 QY PIE PASS。create-game-assets 的 asset_report.py 已核对 16 张 640×800 原图和汇总图，使用 build_preview_sheet.py 四列、单格 384、间距 5。unreal-cpp-gameplay 用于工程版本、骨架接入与后台实测，未动 C++。performance-optimization 用于记录三角面、骨影响和材质批次，整场预算由客户端复测。

## 建骨协议

第一章第 1 关后山修炼，依据 [v01](../Concept/XiaoYan_Teen_QingYi_Concept_v01.png)。**骨架和坐标已发布**，角色与动作只读本目录，在各自工作树生成副本。权威数据是 [rig.py](rig.py) 的 `BONES[骨名] = (父名, head, tail)`，共 22 骨。

```python
import runpy
api = runpy.run_path(str(path_to_rig_py))
rig = api["build_rig"]()  # Blender Object 模式，无重名 Armature
```

- 米制，Z 上、−Y 前、角色自身左侧 +X 为 `_l`。含发高 1.75 m，脚底 0，眼线约 1.57，腰带中心约 1.085。A 姿势两臂离垂线 30°。左肩、肘、腕为 (0.166,0,1.382)、(0.307,0.012,1.138)、(0.435,−0.016,0.916)。左髋、膝、踝为 (0.092,0,0.924)、(0.115,−0.025,0.512)、(0.138,0.002,0.088)。右侧只反 X。
- 角色美术请在分件上写 `obj["bone"]="upperarm_l"` 等，或以骨名开头。衣领、胸口、吊坠标 spine_02，腰带、下摆标 pelvis，脸发标 head。卷袖标肘部附近的 upperarm 或 lowerarm 并带侧别。保留材质基础色。文件按米交，网格可有对象变换。
- 动作设计请用生成的骨架副本，骨本地 Y 指向尾端，局部 X 为全局 +X 在骨垂面上的投影，root 与锁骨改用全局 +Z 对齐本地 Z。默认 XYZ 欧拉，双侧抬臂向前、屈肘和抬膝均从局部 X 负角起试，屈膝正角。只动 pelvis 和子骨，root 和骨架对象恒等，禁止缩放与根位移。提交含有效 Action 的 .blend，标明 fps 和首尾帧。名称 A_QY_Idle、Run、Dodge、Punch1、Punch2、Punch3、Pull、Burst 均带 A_QY_ 前缀。
- TA 统一转换 UE 厘米与 +X 朝前，客户端程序驱动位移。骨架版本变更需先通知 ART-26、ANIM-02 和 CL-11。

## ART-26 第二版形态接口 · 兼容 QY_01

请另存 `Model/XiaoYan_Teen_QingYi_v02.blend`，保留 v01。使用相同 A 姿势、分件名、bone 属性、对象矩阵和顶点顺序。仅在需要变形的网格上添加相对 Basis 的 Blender Shape Keys。默认值均 0，满值 1。不增指骨，不做驱动，不在 Basis 改形，不增删顶点或面。

| 名称 | 覆盖分件 | 满值 |
| --- | --- | --- |
| Fist_L | 人物自身左手，+X 侧 Palm、Finger、Thumb 等 | 收拢握拳，拇指在外 |
| Fist_R | 人物自身右手，−X 侧 | 同上 |
| Blink | 双眼、睫毛、眼皮与需要联动的眼部细节 | 完整闭眼，睫毛弧保留，眼白与虹膜不外露 |

同名键可以分布于多个对象，TA 依对象矩阵与顶点序拼接成整身同名 Morph Target。请检查 0、0.5、1 三档。带尾由 TA 调权，不需改造型。角色美术交付后只读，TA 负责 UE 与单独三键验收。PM / CL 通过 SkeletalMeshComponent.SetMorphTarget 按名驱动，切换或重置时三键归零。三键已在 v02 验证。
## v01 · 历史首版联调

第一关后山修炼。ART-26 v01 与 ANIM-02 源哈希及逐帧检查见 [v01.json](v01.json)。在 TA-09 分支按同路径取 `Content/Doupo/Characters/XiaoYan/Teen/QingYi` 整目录的 11 个包，勿取 Saved 内临时件。客户端装入 `/Game/Doupo/Characters/XiaoYan/Teen/QingYi/SK_XiaoYan_Teen_QingYi`，同目录含 Skeleton、M_QY_Palette 和八条 A_QY_ 动作。Z 向上，+X 朝前，缩放 1，脚底为零，含发高 175.024 cm。胶囊中心为挂接点时下移胶囊半高，碰撞与角色位移由客户端管理，无根运动或物理布料。

UE 5.8.4 传统 FBX 导入提示姿势相对矩阵不一致，随后自动重建成功。22 骨、单材质、16 种颜色、52,696 三角面，最多三骨权重。按 60 fps 就近取整重采样，动作时长与设计时长最大差 3.34 ms。播放倍率可用导入秒数除以设计秒数，Idle、Run 循环，其余单次。判定按玩法时间。初版未握拳、未眨眼，腰带尾有抬腿穿插风险。待实机复核贴身动作、夜景和性能。
