# ENV-01 · 萧家后山灰盒复核

2026-12-26 · 场景美术 · 待验收。基于 [ART-10](../../docs/art/ART-10.md) 的 [GLB 副本](../../SourceArt/Environments/ENV01/HillCourt.glb) 与 [GD-06 v0.1](../../docs/design/GD-06.md)。**12 米只用于首轮试摆。** UE 资产导入通过，近身视野待实机复核。

![首轮俯视布局](Plan.png)

## 机位与净空

| A 出生，中心距 550 cm | B 修炼，拉近至 220 cm |
| --- | --- |
| ![出生](A.png) | ![修炼](B.png) |
| C 岩间眺望 | D 侧视，检查脚底与靶底 |
| ![眺望](C.png) | ![侧视](D.png) |

四图为 Blender 5.3 离线检查，重设检查灯光和材质颜色。白色胶囊仅示意半径 40、半高 90 的占位。A/B 采用 16:9、水平 FOV 68°、近裁剪 8 cm、Yaw −90°、Pitch −14°，自由臂长 480，支点 (45,350,170)，相机约 (45,816,286)。C、D 是检查机位，自选水平视角 78°、64°。详见 [相机与原始几何](scene.json)，Blender 米转 UE 厘米为 (100x,−100y,100z)。

- A 桩身靠中岩，桩底被胶囊部分挡住。B 同机位仅改靶位，桩顶仍可见，下段与接触区明显被挡。完整胶囊比角色轮廓保守，交 CL-07 用实际角色复查自由、锁定、贴边转镜与命中特效，主策划评估是否调镜。
- C 中岩和右岩之间可见空背景，原件无山谷远景。主美可据此核对留景方向。D 检查两者落地，平场上没有中间障碍。
- 三岩包围盒最靠出生侧的 Y 为 −255.65，均在 X ±150、Y −250 至 450 的净空外。出生背后至 Y 1000 无其他网格，圆场止于 Y 600，镜头可越界。简化碰撞若外扩需复测。人和靶的 560 / 574 半径限制、岩石阻挡及相机缩臂由客户端实现。

## UE 5.8.4 资产清单

[独立工程](Env01.uproject) 内 /Game/Probe/HillCourt，Interchange 自动导入，未建地图。见 [日志摘录](import.txt) 和 [完整资产路径、包围盒及槽位](ue.json)。5 个 StaticMesh 共 356 三角面，3 个材质实例，无图像贴图。按原始几何核对 5/5 三角面数一致，包围盒各分量差小于 0.01 cm。下表单位为厘米，中心取包围盒 XY。

| 原名 | UE 名称辨识 | 中心 XY | 宽 × 深 × 高 | 三角面 | 材质 |
| --- | --- | --- | --- | ---: | --- |
| Court_12m | _unassigned 无后缀 | 0, 0 | 1200 × 1200 × 24 | 252 | Clay |
| TrainingPost | ee4175 | −32, −52 | 52 × 52 × 160 | 44 | Timber |
| RearStone_L | 4a3fd3 | −265, −330 | 207.41 × 148.70 × 122.49 | 20 | Slate |
| RearStone_C | fdc928 | −60, −430 | 242.52 × 196.24 × 193.95 | 20 | Slate |
| RearStone_R | 84003a | 245, −380 | 210.57 × 206.25 × 93.57 | 20 | Slate |

变换已烘焙。圆场与三岩在原点按单位缩放放置，顶面 Z=0，保留岩石埋深。CL-07 只挂一个 Timber 网格，若道具根在靶底中心，网格相对偏移 (+32,+52,0)，根从 (0,−200,0) 拉至 (0,130,0)。若直接摆烘焙网格，初始世界平移 (+32,−148,0)，拉近后 (+32,+182,0)。重设底心枢轴后取消补偿。避免残留原桩或重复碰撞。TA 接手核对命名、枢轴及正式材质，勿依赖导入哈希名。

## 复查

[源目录](../../SourceArt/Environments/ENV01/) 内 Review.blend 保存初始位置，查看 B 时将 TrainingPost 网格世界 Y 从 2 改为 −1.3 m。复跑使用独立工作区副本，脚本会覆盖本任务的同名验证产物。原 GLB SHA256 为 B26AB2DAFE731EC7FBAFCAF7178933FD59CF90022C9888334BDDAE1BE08CB2B9。

~~~powershell
$src = "$PWD\SourceArt\Environments\ENV01"
$ue = 'D:\Softwares\Epic Game\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& $ue "$PWD\Handoff\ENV01\Env01.uproject" '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities' -unattended -nop4 -nosplash -NoSound -NoLiveCoding -run=pythonscript -nullrhi -NoShaderCompile "-script=$src\verify.py"
& D:/Softwares/blender/blender.exe -b --factory-startup -t 6 --python-exit-code 1 -P "$src\views.py"
python "$src\plan.py"
~~~

布局脚本使用 Pillow 和微软雅黑。命令行导入未验证 UE 渲染、灯光、材质编译、碰撞、牵引复位及实机体验。所有 ENV-01 副本已释放，正式集成由客户端另行接入。
