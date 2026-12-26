# ANIM-02 青衣锁定跑动 · Travel 首版待验收

[同轨迹对照视频](Travel.mp4) 依次为左移、右移、后退，每段左侧复用 V03 的 A_QY_Run，右侧为新动作。两侧用相同的 6 m/s 地面运动与 0.6 m 网格，先看三个原速周期，再看一轮四分之一速。[关键姿态](Travel.png) 每行前两格为旧版，后两格为候选。

## TA 接手

独立源 XiaoYan_Teen_QingYi_Travel.blend 只含以下三条。QY_01 副本 22 骨，骨名、父子关系与参考矩阵逐骨核对，物体及 root 恒等。青衣 v04 为验证时装配的同姿网格。沿用原骨架，只烘焙附加动画，保留原八条和 V03。关闭根运动，程序控制水平位移。

| 动作 | Blender 移动 | UE 角色局部移动 | 设计 |
| --- | --- | --- | --- |
| A_QY_RunLeft | +X | −Y | 左脚外跨，右脚从后方收步 |
| A_QY_RunRight | −X | +Y | 右脚外跨，左脚从后方收步 |
| A_QY_RunBack | +Y | −X | 抬膝向后落脚，支撑脚相对身体向前送 |

60 Hz，F1–37 含闭合帧共 37 点，36 间隔合计 0.6 秒。与原直跑同相，F1–7 右脚支撑，F19–25 左脚支撑，F37 回到 F1。6 m/s 时每帧 10 cm，每周期 3.6 m。Fist_L/R 预览均为 0.58。TA-09 原导出函数仅在内存中指定三条名称和独立输出目录。试烘焙均生成 FBX，导出采样首尾骨点位置差为零，见 [记录](bake_check.json)。未回读 UE。

## 验证与选择

game-feel 检查节拍、视线、支撑和同速位移。create-game-assets 检查 216 张 540×540 帧和 1120×912 对照表尺寸。用 120 Hz 采样测量匀速直线时每个支撑段内脚踝相对于落点的最大水平误差，鞋底取变形网格最低点。

| 动作 | 水平误差 cm | 最大下沉 cm | 最小踝距 cm | 头部偏航绝对峰值 |
| --- | ---: | ---: | ---: | ---: |
| 左 | 0.057 | 0.407 | 32.55 | 2.08° |
| 右 | 0.060 | 0.418 | 32.55 | 2.08° |
| 后 | 0.056 | 0.326 | 42.06 | 1.43° |

[原始数据](support.csv) 与 [汇总](checks.json) 覆盖四主方向和四象限各 25%、50%、75% 的横移权重。60 Hz 逐帧检查左右靴及小腿、腰带尾与裤、衣摆与裤、翻袖与上衣、戒与脸颈、手与脸眼衣领六组网格，未检出相交。[补测](intermediate.json) 另按 120 Hz 检查四象限各 12.5%、37.5%、62.5%、87.5%，六组也无相交。仅覆盖所列部件和采样时刻。

## 锁定移动接入建议

先验收三个主方向。以实际水平速度除以 6 m/s 驱动播放倍率，换向保持共享循环相位，停步回待机。用角色局部速度选前或后及左或右，避免左右或前后相反动作互混。绕桩时保持朝靶，用实际切向速度驱动脚步。直接混合并以 6 m/s 持续斜跑时，支撑滑移可达 19.37 cm，鞋底下沉可达 7.10 cm，不建议直接用于持续斜跑。

可选 [骨盆补偿表](pelvis.json) 仅用于同相位斜跑。设 UE 角色局部速度 X 向前、Y 向右，非零速度时横移权重 w = |Y| / (|X| + |Y|)。按符号选择 Forward_Left、Forward_Right、Back_Left、Back_Right。按 w 混合骨骼局部旋转和位移。每组 36 行，F1 对应第 0 行，按周期相位乘 36 在相邻行循环线性插值，取得三个 XYZ 系数向量。令 t = w − 0.5。

    Δpelvis = w * (1 − w) * (c0 + t * c1 + t² * c2)

混合后只给 pelvis 加组件空间偏移，单位 cm，轴向前、右、上。按需要转父骨空间。主方向偏移为零，无需额外提速，不改 root、胶囊或程序位移。表中采样最大修正量 11.79 cm，需观察急换向时的重心跳动。

[离线补偿估算](offset_checks.json) 按局部四元数球插值和骨盆整体平移计算，四象限共 28 组恒定权重，120 Hz 下支撑水平误差最大 0.855 cm，四个 45° 方向均小于 0.08 cm，最深下沉 0.372 cm。尚未接入客户端。TA 与客户端需在 UE 复核压缩后循环、锁定绕桩、斜向急停换向、贴墙与攻击切换。若不接补偿，建议先限主方向并缩短混合过渡。

## 本地复跑

在 ANIM-02 工作树根执行。依赖同树或相邻 TA-09 的 Rig、ART-26 的 Model/V04，以及同树 Animation/V03。使用 Blender 5.3、Python、FFmpeg、微软雅黑和项目技能脚本。生成会覆盖本目录对应产物，临时输出在 _work。

```powershell
$d = 'SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/Travel'
$b = 'D:/Softwares/blender/blender.exe'
& $b -b --factory-startup --python-exit-code 1 -P "$d/travel.py"
& $b -b --factory-startup --python-exit-code 1 -P "$d/bake.py"
foreach ($mode in '--full','--extra','--offsets','--render') {
    & $b -b "$d/XiaoYan_Teen_QingYi_Travel.blend" --python-exit-code 1 -P "$d/validate.py" -- $mode
    if ($LASTEXITCODE) { throw $mode }
}
python -B "$d/review.py"
```
