# UE06 后山 · Pass6D 远山候选

PM-28，M1 后山月下独练 C。UE 5.8.4 独立工程实拍，待制作人和主美验收。TA 核对材质与导入，客户端接手流送验证。实景来源为 Genesis A01 原始三层实物、主美 ART27 的正面和 303f66d 的 04/05 分区。旧 [Pass6B 与 Pass6C](../README.md#pass6b-与-pass6c-存档) 只供问题复现。

[出生 A](Shots/A.png) · [Short](Shots/Short.png) · [090°](Shots/Orbit090.png) · [180°](Shots/Orbit180.png) · [270°](Shots/Orbit270.png) · [150°](Shots/Orbit150.png) · [210°](Shots/Orbit210.png) · [宽 165°](Shots/Turn165.png) · [宽 180°](Shots/Turn180.png) · [宽 195°](Shots/Turn195.png)

[Proposed A](Shots/ProposedA.png) · [A 锁定](Shots/ProposedA_lock.png) · [220 自由](Shots/ProposedB220.png) · [220 锁定](Shots/ProposedB220_lock.png) · [170 自由](Shots/ProposedB170.png) · [170 锁定](Shots/ProposedB170_lock.png) · [贴中岩](Shots/RockC.png) · [跳起仰视](Shots/JumpUp.png) · [跳起俯视](Shots/JumpDown.png)

## 接手与冻结

- 从 a82c966 到本候选，Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit 仅替换 [三包及其 SHA-256](final.txt)，SM_Ridges、SM_Grove、T_Summits。35 包共 42,415,524 字节，[32 包](frozen.json)沿用原件。旧提交 2910b74 仅为存档，合入以候选完整状态为准。已释放上述三包，不改 L_Moonlit、5752e87 木桩、绳结、材质、三岩与碰撞。
- [UE 独立读回](audit.json)，14 个网格合计 294,669 三角含临时活动靶。地图无玩家和固化靶，镜头与木桩仅拍摄时创建。未启动新生成、外发或性能压测。D3D12、PCD3D_SM5 离屏启动段另有 13 条 LogAutomationTest Condition failed，原因未确认。脚本记录 CAPTURE COMPLETE，退出 0，未见材质编译及脚本错误。已[释放 GPU](../GPU.md)。
- [输入与轮廓](geometry.txt)及[独立空间检查](space.txt)。维持实际三层半径、XY、顶色、前方 ±48° 脊线。±50° 内相对旧版 Z 最大差约 0.078 mm，发生在接区的包络边。其余侧后沿方位平滑孤立针峰，并将正向实体林梢重新落在坡面。6C 与 6D 两个山林 GLB 散列相同，6D 仅改变纹理采样。

## 实拍复核

- [相机表](Shots/eyes.json)及[106 帧像素核验](pixels.json)。UE05 的 48 个原眼位和 6B 全部 106 组、6C 的 14 组逐字段匹配。1920×1080，保留 68°、84° 与实测 83.9331° 水平角。Proposed 430/485、支点高 140、肩偏 85，锁定注视靶底上 100。全周每 15°、四段各 5 张、后方 17 帧连转、左右横移、三岩缩臂与起跳 +90 cm 静态极限。未跑玩家胶囊、动态避障、25° 近转、青衣、HUD、PIE 或打包性能。
- [同眼位回投](final.txt)。旧 x947 的中层尖峰和左 35 px 落差从 52.93 降至 6.12 px，宽视角从 42.82 降至 6.88 px。04 岩壁改为按世界高度选取有效内部段，空缺区由弱底纹承接，压低拉长残影。谷雾按三层独立高度与局部浓度错开，保留净岩面，未重新贴天幕。
- 6C 的[峰顶纵拖](../StudyC/Orbit180.png)来自超限后重复取底纹首行。6D 在有效行结束前淡出，x826–875、y110–155 横向相邻像素亮度差均方根从 1.621 降至 0.611。[270° 原直线](../StudyC/Orbit270.png)对应底纹 300° 回绕，改为跨过滤波宽度后再渐入。沿 108 行回投，跨 4 px 绝对亮度差 P90 从 7.35 降到 0.99。实拍两处未再见旧条纹。
- [接区](ring.txt)与[背缝](seam.txt)未见贯穿横切或露底。背向天空两侧均值均为 45.28。R599/601 显示绝对亮度差中位从 11.81 降到 1.85，包含草影。[A 地面中位](visibility.txt)保持 127.62。
- 待选改进有 270° 右部雾仍较平、地面偏冷平、草环、竹簇和树冠硬三角、古树主干光滑、月牙光斑偏心。中岩缩臂时木桩遮住左部。保留给下一轮前景和实际操作验收。

## 复跑

从 Tools/Environment/ENV03 运行系统 Python prepare.py、details.py、inspect06.py。原画路径和 SHA-256 校验在 paint.py 和 panorama.py。按 [UE05 参数](../../UE05/README.md) 用新的空白 Saved/ENV03/Pass6E，UE NullRHI 运行 build.py，退出后系统 Python 执行 pin.py Pass6E 保留 32 包，再 UE NullRHI 运行 audit.py。核对包散列后获批短拍时执行 shots.py，不复用旧 Shots 目录。归档至独立副本后用 compare.py、visibility.py、ring.py、seam_audit.py --ue06、final06.py 做本版复核。旧 trace06.py、check6c.py 在 2910b74 针对当时的源与临时 C 工程使用。
