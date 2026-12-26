# TA-09 · 萧炎 · 少年期 · 青衣 · QY_01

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

同名键可以分布于多个对象，TA 依对象矩阵与顶点序拼接成整身同名 Morph Target。请检查 0、0.5、1 三档。带尾由 TA 调权，不需改造型。角色美术交付后只读，TA 负责 UE 与单独三键验收。PM / CL 通过 SkeletalMeshComponent.SetMorphTarget 按名驱动，切换或重置时三键归零。此段是接口约定，交付状态见版本记录。
## v01 · 首版联调

第一关后山修炼。ART-26 v01 与 ANIM-02 源哈希及逐帧检查见 [v01.json](v01.json)。在 TA-09 分支按同路径取 `Content/Doupo/Characters/XiaoYan/Teen/QingYi` 整目录的 11 个包，勿取 Saved 内临时件。客户端装入 `/Game/Doupo/Characters/XiaoYan/Teen/QingYi/SK_XiaoYan_Teen_QingYi`，同目录含 Skeleton、M_QY_Palette 和八条 A_QY_ 动作。Z 向上，+X 朝前，缩放 1，脚底为零，含发高 175.024 cm。胶囊中心为挂接点时下移胶囊半高，碰撞与角色位移由客户端管理，无根运动或物理布料。

UE 5.8.4 传统 FBX 导入提示姿势相对矩阵不一致，随后自动重建成功。22 骨、单材质、16 种颜色、52,696 三角面，最多三骨权重。按 60 fps 就近取整重采样，动作时长与设计时长最大差 3.34 ms。播放倍率可用导入秒数除以设计秒数，Idle、Run 循环，其余单次。判定按玩法时间。初版未握拳、未眨眼，腰带尾有抬腿穿插风险。待实机复核贴身动作、夜景和性能。
