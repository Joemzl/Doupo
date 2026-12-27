# TA-10 · FitA_v01 · 仅限联调

**交 CL-12 先试 30 段。** 第一章第一关 1-3 萧炎 · 少年期 · 青衣。UE 5.8.4 独立空工程冷重载通过。源为 ART-29 c902ffd 锁序三角件，头是 ART-28 fbd4881，TA 绑定 65af085，动作逐条取自 d0610ba take.json。此批不用旧身。保留旧的公共骨架协议，使用随附独立 Skeleton，不合并入客户端其他骨架。

CL-12 1b9381d 的 -M1FitA 读取客户端 Saved/FitA/Content。按此子树放置，保留所有相对路径，不在客户端正式 Content 重复放置。仅新增，不覆盖同名异版包。核对 [37 包散列及 30 段回读表](ue_fit.json) 的 packages，先载入 SK 再载入同目录动作。不要让烹饪或资源清理带走仅由软路径引用的序列。

- 迁移根 `/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01/`。网格 `SK_QY_FitA.SK_QY_FitA`，配套 `SK_QY_FitA_Skeleton`。动作名与报告 clips 相同，软对象后缀用同名。三套临时材质 M_FitA_Head、Cloth、Detail，依赖 T_FitA_Head / Cloth，细节用顶点色。两面渲染，未接正式法线和 ORM。无 Physics Asset、碰撞或新增骨。**试用路径不可当最终引用**。正式路径待制作人放行。
- +X 前，+Y 右，厘米，脚底 0，发尖 174，网格比例 1，无额外导入偏航。胶囊中心挂接时按客户端实际半高下移网格。根恒等，程序独占移动与判定。按 source_s 比例映射 ue_s，后闪 0.28 秒接独立可打断 0.20 秒回架。280 ms 有输入即转吸掌，105 ms 只作视觉过渡。Jump / Land 跨窗保留余时，空招按 spine_01 子树叠加。
- [控制表](../Head_Edit02.md)。本 SK 的 Blink、Fist_L/R、Look 八键均读回，组件赋值通过。形态由程序或动画蓝图驱动，30 条序列只含骨骼，未携带表情曲线。试验握拳沿用真实件 Flex，非成品拳型。FistFace、Palm 是拟挂点，尚未建 socket。
- UE Commandlet 导入 4 条绑定姿势告警，FBX 已重建，冷重开 0 告警。原始及压缩骨点、骨名、父级、材质槽引用、包摘要已验。未验实际客户端着色、打包、实机或 FPS。正面三拳压缩回读与新手掌权重重建的前伸约 84.74 / 84.14 / 85.17 cm。空一最早、空二和空三示例高度仍有超窗风险，保留判据。三角 300426，试验负载需独立量测。
- v01 保持与动作岗同一版。低头和左转叠低头、指根和拇指、耸肩腋底、抬膝时前摆与带尾尚有问题。领缘纠正未装入本批。不得作为成品验收。

## 增量 0f521e3 · 可选近身工程试样

不改 e697dbe 的 37 包。另增 15 个同目录 `A_QY_Close{1,2,3}_{066,082,095,108,112}`，总计 45 动作与 7 依赖。全名、输入哈希、各段 source_s / ue_s / contact_s 和 52 包哈希见 [ue_short.json](ue_short.json)。计时用 0.62 / 0.62 / 0.88 秒，映射 37 / 37 / 53 个 60 Hz 间隔。接触时间 220 / 200 / 320 ms。每次段起按程序只读预测扫掠后中心距定档。66–112 cm 内相邻两档，例 100 取 095、108，权重 5/13，仅 spine_01 子树十二骨作局部最短弧 Slerp，下身沿同相位 Punch。上一显示姿态在 85 ms 内平滑过渡，保留握拳权重和原时钟。斜打、落空、空中、遮挡、缺片或超域回到原拳。没有额外位移或判据。

用真实 FitA 手和 UE 压缩骨点对照 ANIM-03 指定的 ENV-03 UE01，27 个距离与拳次样本全部有缝，最小 1.37、最大 2.54 cm。short.contacts 的 gap_cm 正数代表留缝，按实际闭拳手部逐顶点沿轴投靶。此处尚未模拟连续扫掠、完整 85 ms 转接和受击后摇，不可作为命中验收。

## 客户端上手

- CL-12 b6df0c4 的 TrainingScene.cpp 以半径 40、半高 90 cm 的胶囊为根，Body 相对 (0,0,−90) cm，碰撞关闭，保持比例 1、相对旋转 0。出生时先加载 SK_QY_FitA 与 A_QY_Idle，初始化同骨架姿态，待机 t=0，五个控制输入回零，按 HandWeights 更新后再显示。A 姿为绑定参考，不作出生画面。旧 SK_XiaoYan_Teen_QingYi 名不能直接解析本试件，请统一切换试件根与网格名。
- 三槽依次 Slot_Head → M_FitA_Head、Slot_Cloth → M_FitA_Cloth、Slot_Detail → M_FitA_Detail。直接使用网格默认槽，勿把旧单材质全覆盖。角色包不依赖场景材质。
- TrainingPose.cpp 已有 SetMorphTarget 写 Fist_L、Fist_R 与 Blink，现有键可用。转视使用 [控制表](../Head_Edit02.md) 的八个 Look 键，含负数。复位时全部归零，避免同名曲线重复覆盖。旧代码的 Palm_R 探针预期为 false，暂取 hand_r 或 hand_l 骨，不当拳锋。客户端1b9381d 首轮已接 37 包和八键。详见[轨迹、实机与未验范围](../FitA_review.md)。
