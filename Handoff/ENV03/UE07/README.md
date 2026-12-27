# ENV-03 · UE07 前景候选

后山月下独练 C，M1，PM-28。基线 c2b5ce0。真实 Genesis A01、ART27 既有材料及 6D 山景。独立 UE 5.8.4，Pass7B，分辨率 1920×1080，待制作人与主美核视觉、TA 核材质、客户端实机联调。无新增在线生成和资源引用。

| 检查 | 上一版 | 当前实拍 |
| --- | --- | --- |
| 出生 | [6D](../UE06/Pass6D/Shots/A.png) | [A](Shots/A.png) · [Short](Shots/Short.png) · [锁定](Shots/ProposedA_lock.png) |
| 550、220、170 cm | [6D](../UE06/Pass6D/Shots/ProposedA.png) | [550](Shots/ProposedA.png) · [220](Shots/ProposedB220.png) · [170](Shots/ProposedB170.png) · [锁 220](Shots/ProposedB220_lock.png) · [锁 170](Shots/ProposedB170_lock.png) |
| 树、根与叶 | [首拍](First/Bark.png) | [树皮](Shots/Bark.png) · [转侧](Shots/Turn300.png) |
| 木桩 | [6D](../UE06/Pass6D/Shots/Face.png) · [首拍](First/Cord.png) | [近身](Shots/Face.png) · [麻绳](Shots/Cord.png) · [侧面](Shots/Side.png) |
| 岩面与缩臂 | [6D](../UE06/Pass6D/Shots/RockC.png) | [石面](Shots/Stone.png) · [左](Shots/RockL.png) · [中](Shots/RockC.png) · [右](Shots/RockR.png) |
| 草缘、裸坡、极限 | [6D](../UE06/Pass6D/Shots/Orbit180.png) | [后](Shots/Orbit180.png) · [俯视](Shots/Plan.png) · [边界](Shots/EdgeLow.png) · [跳仰](Shots/JumpUp.png) · [跳俯](Shots/JumpDown.png) |

## 交接边界

正式路径 Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit，独立 L_Moonlit 零变换。版本内 35 包，按本次散列释放 9 包，除下列指定文件外[其余 26 包](frozen.json)不变。实测与九包 SHA-256 见 [quality.txt](quality.txt)，空间见 [space.txt](space.txt)，重开见 [audit.json](audit.json)。

- SM_Ancient、SM_Crown、SM_Verge 与 T_Bark。将弯曲主干上的局部皮脊错开、收束到根部，分叉添小叶群。场外竹丛高低错开，草沿斜坡成段退开。R1182 内未见超过 13 cm 的树草三角，玩法圆柱内没有新增穿入件。
- T_Loam。保留 ART27 砂岩与冷色外侧，中央调回暖灰，取 A01 林冠样本做左侧斑驳底色。此层为静态明暗，独立月光仍投真实动态阴影。SM_Court 和 SM_Apron 未改。原检查假定 R570 外逐像素完全一致，实测暖色扰动延伸至约 R611，改为核实两侧共用网格接边、贴图周期及最终显示差。R599–601 纹理与旧版最大通道差 3，Plan 3600 方位跨界亮度差 P50 为 1.86，前版 1.85。出生下部中央区域 RGB 中位从 126/141/164 到 137/141/145。
- M_Stars 和 T_Sky。去掉天空贴图的独立光斑，材质从真实 SM_Crescent 边界得出世界中心，逐像素算朝向与相机光线夹角。地图必须以原有零变换流送。月晕环带亮度重心相对月心的水平偏移在 Short 由 +16.35 px 降为 −0.18 px，垂直为 +3.39 px，包含天空渐变和星光。A、Short、ProposedA、锁定与跳仰同测，未调全局曝光。
- M_Crags。已有 T_Stone 用世界坐标三向投影、按法线平方混合，减少侧面 UV 拉长。原网格、阻挡轮廓及峰高 112/164/88 cm 均不动。M_Crags 贴图取样从 1 次增至 3 次，需要 TA 在目标设备复核。
- T_Cedar。压低木纹偏橙，按原生绳管 215 个截面的实际转角恢复绳股接触暗部。布结所在图集四分之一区域像素相同。M_TrainingTarget、SM_TrainingTarget、SM_Crags 与 5752e87 一致，[C3 接触数据](../C3/README.md)仍沿用，底心、坐标、半径与红结接触面未动。无玩法地图、判定或碰撞改动。

## 验证与余项

[30 组相机](Shots/eyes.json)，[原帧散列](pixels.json)。27 组与 6D 同眼位逐字段核对，另加 3 组局部特写。[首拍 A](First/A.png)和[首拍背向](First/Orbit180.png)等 5 张保留作本轮迭代依据。独立工程临时桩，不含角色和 HUD。Moon、SkyFill、SleeveRim 保留 3.85 / 2.24 / 2.63 和原始方向，唯一主光优先级 1。D3D12、PCD3D_SM5。首导空槽经脚本绑定后重开核对。启动前段同 6D 出现 13 条 LogAutomationTest Condition failed，根因未确认，未见脚本、材质编译错误，抓帧完成并正常退出。[GPU 已释放](GPU.md)。

35 包磁盘 45,351,921 字节，含靶共 308,931 三角，较上版增加 14,262。未做性能跑批。仍有部分场边弧线、叶片硬角，极近绳圈和岩体切面可见，贴中岩时桩会遮挡左部。需要客户端复测青衣发肩、带尾、斗气和 HUD 识别、动态避障、PIE 与打包表现。未替用户作最终验收。

## 复跑

在专树执行 Tools/Environment/ENV03 下的 prepare.py、details.py，Python 禁写缓存。产物在 SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE07。沿用 [UE05](../UE05/README.md) 的 UE 命令与插件，在 Saved/ENV03/Pass7C 下以新空工程 Stage.uproject 运行 NullRHI build.py。退出后系统 Python 执行 pin.py Pass7C，再启动 NullRHI audit.py 校验序列化结果。获批窗口离屏执行 shots.py，归档副本核对 quality07.py。不得重用已有原帧目录。旧版专用脚本以对应提交的输入及 OUT 为准。
