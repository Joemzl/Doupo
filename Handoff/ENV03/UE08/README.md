# ENV-03 · UE08 后山近景增量

PM-28，M1 月下独练 C。以 UE07 ddbd535、Genesis A01 和主美 ART27 桩身设计为准。独立 Pass8B 试装。无外发或新增服务，未改青衣、玩法、光源、曝光或月晕。交制作人和主美复核视觉，TA 复核材质编译，客户端核动态表现。

## 完整装配与五包增量

**新副本按 [Moonlit.sha256](Moonlit.sha256) 装齐 35 包**，保持清单中的工程根相对路径。含 1 张地图、14 个网格、14 个材质和 6 张贴图，共 45,367,896 字节。确保文件已从 Git LFS 还原。仅在完整 UE07 基线 ddbd535 上升级时可只替换下表五包。quality.txt 前五行记录本次增量，UE07 的 26 包保留表也只覆盖部分文件。

在目标工程根目录（包含 Content 的目录）用 Git Bash 运行以下命令。若只复制了 Content，将参数换为清单的实际路径。

```bash
sha256sum -c Handoff/ENV03/UE08/Moonlit.sha256
```

确认 35 行均为 OK 且退出码为 0。缺包或散列不符时按报错路径补齐 f266c78 实物后复验。已将本树文件与该提交的 Git LFS oid 和大小逐项核对，再用同一清单核验工作树与独立 Pass8B 副本，均通过 35/35。

下表五包沿用原路径、原槽位，已释放给集成方。其余 30 包与 ddbd535 逐字节一致，含地图、全部网格和 T_Cedar。脚本与源在 Tools/Environment/ENV03 和 SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE08。

| 文件 | 内容与取舍 |
| --- | --- |
| M_TrainingTarget.uasset | 在原纹理上依据真实绳管 UV 和截面旋转补斜向麻股、受压暗部、木面纵裂。用屏幕导数降低缩小时的绳股反差，最大额外减幅 29%。布结和木端面所在两个下半象限不加纹。绳端开口不封。 |
| M_Ancient.uasset | 维持主美认可的局部树皮明暗与分组，无额外几何。硬折和光滑感在个别角度仍存在。 |
| M_Crown.uasset | 叶冠保留试件的分组冷暖、朝月亮边。 |
| M_Verge.uasset | 与叶冠共用 leaf.ush 算法，仅将新增迎光量乘 0.60，保留原明暗和天际。 |
| T_Loam.uasset | 从试件九组改成六组，取消左下重复枝痕、右下石片独立旋转。只在 R403–533 cm 范围着色，覆盖 0.1883% 像素，中心和场缘与 UE07 一致。 |

## 同眼位复核

| 镜头 | UE07 原始帧 | UE08 |
| --- | --- | --- |
| 550 | [出生](../UE07/Shots/ProposedA.png) | [出生](Shots/ProposedA.png) |
| 220 | [自由](../UE07/Shots/ProposedB220.png) | [自由](Shots/ProposedB220.png) |
| 170 | [自由](../UE07/Shots/ProposedB170.png) | [自由](Shots/ProposedB170.png) |
| 正面与近绳 | [正面](../UE07/Shots/Face.png) · [绳圈](../UE07/Shots/Cord.png) | [正面](Shots/Face.png) · [绳圈](Shots/Cord.png) |
| 背向 | [林缘](../UE07/Shots/Orbit180.png) | [林缘](Shots/Orbit180.png) |
| 俯视 | [场边](../UE07/Shots/JumpDown.png) | [场边](Shots/JumpDown.png) |

UE 5.8.4 D3D12 离屏 1920×1080，按 [16 个原眼位](eyes.json) 逐字段比对。只保留七张当前关键原帧，前版直接引用 UE07，完整组位于本机 Saved/ENV03/Pass8B/Shots。见 [分件、包散列、帧散列和绳面量测](quality.txt) 与 [独立地图读回](audit.json)。从 Pass8 到 Pass8B，固定绳面局部水平相邻像素的亮度差均方根在 550 / 220 / 170 cm 从 9.23 / 11.92 / 12.35 降至 7.56 / 10.41 / 10.53，近绳特写保持 4.53。背向全宽 y370–539 的综合亮度 P99 从 167.45 降为 152.38，该条带也包含雾和其他林影。两者仅代表静帧。

木靶 SHA-256 为 12f3bddf4727c7d170ff870f76679044f795698f89cfb65a5eae78956733299e。独立工程重开检查 SM_TrainingTarget 默认槽及临时活动组件，均加载 M_TrainingTarget，且包仍引用 T_Cedar。实测临时靶 Y 为 −200、130、−200。LOD0 第 0 节实读 12,024 顶点，按重心匹配 5,364 面，逐面各顶点与 [C3](../C3/README.md) 全部 11 分件坐标一致，最大偏差 0 cm。未回写 C3。

## 复跑

1. 从本任务树执行系统 Python -B，脚本位于 Tools/Environment/ENV03。soil08.py 从 UE07 原 T_Loam 重建 UE08 源图。以新目录 Saved/ENV03/Pass8C 或 Pass8D 创建独立 Stage.uproject。只复制原 35 个包中表列五项以外的 30 个到相同 Content 路径。
2. 按 [UE05 执行参数](../UE05/README.md)，分别用 UE Python NullRHI 运行 materials08.py、audit.py、target_readback.py。materials08.py 只在空槽位建立四个材质和一张地表纹理。目标路径已有文件时须换新副本。系统 Python 执行 quality08.py Pass8C --before-shots（目录名和实测一致）。
3. 独占短拍期间用离屏编辑器执行 shots.py。随后系统 Python 执行 quality08.py Pass8C，若已复制本次五个候选回树，可加 --published 比对 35 项。每次重建 UE 序列化标识可能不同，未改 30 包严格按 ddbd535 的 LFS 散列验收。

## 边界

本次编辑器报错仅有中文启动的同类 13 条 Condition failed 在引擎初始化前出现。依据 11484c6 的 Tools/VFX/VFX03/StartupCheck.md，来自 Core 本地化冒烟测试，CreateErrorMessage、CreateErrorMessageWithContext、StructuredLogFormat 分别 7、4、2 条。实查 CL-12 的 EngineControl/Control.log 行 1584–1596，b7213ee/Tests-30.log 行 1578–1590，CameraB/Tests.log 行 1592–1604，三者均早于初始化，后两份各 9 和 13 项项目测试成功。两份 EnglishCI.log 对照分别 0 条同类报错、10 项成功。未改环境语言或过滤日志。

独立相机未加载正式角色、带尾、HUD 或斗气，不含性能计时。仍需正式角色入场后复核远距绳纹动态、青衣轮廓和竹叶亮度、移动与转身抗锯齿及打包兼容性。
