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
