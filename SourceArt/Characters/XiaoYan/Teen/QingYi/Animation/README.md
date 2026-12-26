# ANIM-02 · 萧炎 · 少年期 · 青衣

**接入版本**　原地待机、前跑、吸掌和八极崩沿用本页基础动作。普通拳见 [V02](V02/README.md)，短闪见 [V03](V03/README.md)，锁定左移、右移、后退见 [Travel](Travel/README.md)。实机采用的版本及未验项见 [TA 交接](../Rig/README.md)。

第一章第 1 关后山修炼，依据 [青衣 v01](../Concept/XiaoYan_Teen_QingYi_Concept_v01.png) 与 GD-06。使用 TA-09 发布的 QY_01 试绑脚本生成独立副本，22 骨，rig.py SHA-256 为 `d3bd2921fdc8a971648ab03fb372ccaf2d949a869b0ceed719aa11cfd8108125`。角色造型和蒙皮由 ART-26、TA-09 维护。

[双机位视频](XiaoYan_Teen_QingYi_Review.mp4) · [八段姿态图](XiaoYan_Teen_QingYi_Poses.png) · [手型时序](HANDS.md) · [资产清单](asset-manifest.json)

## TA-09 导出接口

[源文件](XiaoYan_Teen_QingYi_ANIM02.blend) 只含 Armature 和 8 条保留的 Action，默认 Idle，60 fps，首帧 1。以 Action 的 frame_range 取段，**不要沿用场景的 217 帧**。骨骼用四元数键，仅 pelvis 有局部平移。整段 root 无旋转、位移和缩放，米制、−Y 前、Z 上，TA 统一转厘米、+X 前。按脚本逐条采样，取最终求值矩阵，勿将四元数当欧拉读取。

```python
ad = rig.animation_data
ad.action = action
ad.action_slot = action.slots[0]
duration = action["duration_s"]
# normalized_time 在 [0, 1]，闭合帧仅在导出时保留一次
frame = 1 + normalized_time * duration * 60
scene.frame_set(int(frame), subframe=frame % 1)
```

小数帧勿截断。若 FBX 必须整数帧，建议等比例采到 N = round(duration × 60) 个间隔，含端点 N+1 次，UE 以实际序列长度 / 表内秒数作播放倍率或直接按战斗进度定位。命中由客户端实际事件触发一次，Action 自定义属性 contact_s 仅作参照，−1 表示无。顿帧期间动作随战斗时间减速，不在动画内再停帧，打断和 F5 退出当前动作。程序独占全部移动，关闭 Root Motion。

| Action | 秒 / 尾帧 | 关键姿态与接触帧 | 位移 |
| --- | --- | --- | --- |
| A_QY_Idle | 3.6 / 217 | F1 放松戒备，55 吸气侧移，109 回中，163 呼气，217 闭合 | 无 |
| A_QY_Run | 0.6 / 37 | F1–7 右脚支撑，10 蹬离，19–25 左脚支撑，28 蹬离，37 闭合 | 6 m/s，每周期 3.6 m，变速按地速 / 6 |
| A_QY_Dodge | 0.28 / 17.8 | F4 下压，9.4 提膝收身，14.5 落地缓冲，16 对齐无敌结束 | 程序按方向扫掠 4.5 m |
| A_QY_Punch1 | 0.62 / 38.2 | 左直拳，F7.864 蓄力，14.2 接触 (0.22 s)，21.4 后摇 | 0.32 m |
| A_QY_Punch2 | 0.62 / 38.2 | 转髋右直拳，F7.24 蓄力，13 接触 (0.20 s)，20.2 后摇 | 0.26 m |
| A_QY_Punch3 | 0.88 / 53.8 | 左斜上拳，F10.984 蓄力，20.2 接触 (0.32 s)，28.6 后摇 | 0.42 m |
| A_QY_Pull | 0.733125 / 44.9875 | 右手展腕，F11.8 取瞄准 (0.18 s)，17.9875 对应初始 5.5 m 拉到位，23.9875 后摇 | 人不动，程序移靶。非初始距离按实际牵引时间缩放牵引段 |
| A_QY_Burst | 0.9 / 55 | 下沉拧腰，F11.248 蓄力，17.8 右臂发力 (0.28 s)，25 后摇 | 前冲 0.50 m，斗气作用范围另算 |

## 自测

[逐动作检测](verification.json) 由 [verify.py](verify.py) 重开文件比对骨名、父级和参考矩阵，再按 240 Hz 加事件帧检查根骨、骨长、首尾闭合、支撑踝和简化胶囊。clearance 为最小表面间隙（米）和对应秒数。腿、手、头、躯干及前臂只测脚本所列组合，不覆盖服装与网格穿插。闪避双脚主动离地，不纳入锁脚检测。跑步支撑偏差峰值 0.93 mm，站定动作小于 0.72 mm。

接触时手骨末端向前 / 高度（米）分别为一拳 0.859 / 1.316、二拳 0.892 / 1.308、三拳 0.806 / 1.424、吸掌 0.801 / 1.391、八极崩 0.898 / 1.239。QY_01 无指骨，末端是测量代理，手型跟随模型。ART-26 v02 闭拳网格实测见[手型、朝向与三档拳距](HANDS.md)。请 CL-11 联合主策划复核临界距离、混合和动作中断；吸掌与八极崩用实际斗气事件，不以掌端距离触发判定。

从本树根目录运行 Blender 5.3 后台 `-b --factory-startup -P SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/build_actions.py` 重建，先备份人工修订。需同树 Rig/rig.py 或并行树 ../TA-09 的同路径脚本。以 Blender 打开输出副本并运行 `-P` 加 verify.py 路径复测。[节奏定义](beats.py) 也可独立运行。

## 预览与交接

- **game-feel** 检查了蓄力加速、接触、回收、打断交接与根位移归属。动作不发判定或视听事件，需 CL-11 在 UE 验证重复输入、顿帧、取消、F5、30/60 FPS 及近身接触。
- **create-game-assets** 锁定青衣 v01，预览只读 ART-26 同造型 v02 和 TA-09 权重，在本树 Saved/anim 临时副本清零初始形态，按 hands.py 驱动。运行 asset_report 检查 8 张 512×560 单帧和 1248×672 合图，使用 build_preview_sheet 检查肩肘、掌心、支撑脚及衣摆剪影。视频 30 fps，原速后带慢放，运行时以源动作秒数为准。未验 UE 夜景、LOD、服装全表面碰撞和实机帧耗。跑动抬腿时衣摆上翻，黄带与大腿贴近，交 TA 与主美检查。
- [网格记录](mesh_checks.json) 列出预览基准和 60 Hz 靴底检查。[形态建议](hands.json) 交客户端程序驱动。骨架源不含形态或模型。先在模型中确认三键默认值为 0，禁止将预览的握拳与闭眼烘进基础姿态。
- 复跑时从工作树根打开动作源，后台传入 `-P <动画目录>/preview.py -- <青衣 v02 模型.blend> --video`，随后系统 Python 运行同目录 review.py（需 Pillow、FFmpeg 与微软雅黑）。动作定义及手型键可单独用 Python 执行 beats.py、hands.py 检验。此处所有 Blender 调用使用 5.3 后台模式。
- 2026-12-27 在 ANIM-02 树 Saved 下用 TA-09 export.py（哈希见 mesh_checks.json）对归零副本试烘焙成功。八条 FBX 间隔数依上表顺序为 216、36、17、37、37、53、44、54，形态变形点数 670 / 670 / 2980。临时 FBX 不交付，TA-09 负责正式导出。已释放本目录源文件、预览和交接数据，等待主美、TA、客户端及制作人验收。
