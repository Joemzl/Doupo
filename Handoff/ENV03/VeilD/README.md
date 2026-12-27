# ENV-03 · VeilD 木桩遮身材质发布

PM-28 分项放行。场景美术释放独立材质，CL-12 接入，TA 核打包，主美与制作人复审客户端动作期间的状态。仅发布材质，动作中途恢复实心已退回客户端。保留 [C 原始试件](../Veil/README.md) 与 [UE08 原 35 包](../UE08/Moonlit.sha256)。未改地图、默认材质、网格、碰撞或镜头。

## 装配与读回

- [正式包](../../../Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/M_TrainingTarget_Veil.uasset) 为 `Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/M_TrainingTarget_Veil.uasset`。在 UE08 基础上只增加这一件。全新副本按 [Moonlit.sha256](Moonlit.sha256) 的仓库相对路径装齐 36 件，共 45,390,623 字节。前 35 项与 UE08 逐行一致。校验针对 LFS 实物，核验命令见下文。
- 直接沿用 f46da5f [D 留样](M_TrainingTarget_Veil.uasset)，22,727 字节，SHA256 `c91c3ae45d3615a058f7c0463458d4ef4b66fac0f0da6ef5b6b2c8f4db8f9433`。旧 C 的 SHA256 为 `d0bb450a243e5e70dc76d1a442d49efef4cc55e59a5571bb5690805fc5fa2fae`。两者同包名，停机后只装正式 D。Handoff 内的留样不重复装入 Content。
- [UE 5.8.4 NullRHI 读回](readback.json) 在隔离副本完成，36/36，0 错误、0 警告。资产注册表硬软包依赖合查仅同目录 T_Cedar，底色网络实读同一贴图。透明与自发光节点源码分别匹配 opacity.ush 与 fill.ush。单面、逐像素前向受光、景深前合成。冻结 SM_TrainingTarget 的槽 0 仍为 M_TrainingTarget，地图和靶均不用永久挂接 D。
- CL 在原活动靶槽 0 临时切换已预热的动态实例。唯一标量 `OcclusionFade` 默认 1，驱动范围 0–1。0 仍使用透明通道，退出后还原原槽。客户端须显式保证动态引用的 D 在烘焙包内可加载。独立读回没有验证最终烘焙、正式角色或 GPU 耗时。

## VeilD01 动态复核

客户端 8f4af3a，UE 5.8.4 固定步试穿。素材位置为 CL-12 工作树的 `Saved/CL12/VeilD01/`。两套 .txt 的 M1VeilProof 都与同名 .log 的运行 ID 匹配，均为上述 D 散列。Hold60 为 1280×720、1196 张，HoldN30 为 789×550、608 张。按各窗投影跟踪 R26、Z103 的 29×9 绳圈框，读原码值亮度中位。下表记录材料切换前后相邻帧。

| 观察点 | Hold60 | HoldN30 |
|---|---|---|
| 首次进入 | f115→116，137→140 | f58→59，143→137 |
| 吸掌 | f2704→2705，131→136 | f1351→1352，132→139 |
| 后闪 | f3064→3065，133→136 | f1531→1532，128→136 |
| 转锁接崩 | f3784→3785，156→166 | f1891→1892，139→163 |

**材质通过。** 原 C 吸掌绳圈 80→134 的突跳明显收敛，60 Hz 桩顶 145→150。首现未再整桩消失，没再看到柱内衬芯圆盘。转锁同帧分别转过约 11°、23°，下一帧绳圈继续到 174、178。f3796 / f1898 命中前已回原槽 11 / 6 帧，金色地环与爆点可辨。F5 f3420 / f1710 同时换机位，恢复原槽无透明残留。

**客户端待返修。** f2705、3065 / f1352、1532 仍在未锁定的 Pull、Dodge，M1Veil 已记录 blocked=0、alpha=0、solid=1。画面中木柱重新挡住躯干。Idle 又于 f2751、3090 / f1375、1545 开始淡出。动作中途何时回实心由客户端状态控制，本次没有改动。两档上述再进入点均缺完整相邻图，CL 重拍应覆盖动作、回待机和再次淡出的连续原帧，连同 Tab、F5 与命中回归。

**脚环 P2。** 后闪白色脚环在 f3061–3064 / 窄窗 f1530–1531 透过下柱，约 67 ms，切原槽时被遮断。与命中金色地环分开记录。由 CL 与特效在状态调整后复核深度与排序，暂不改材质或几何。

## 独立静帧与 C 版基准

以下为发布前的静态对照。UE 5.8.4，B03f 试穿 + 待机 0 秒，1280×720，HFOV 83.9329°。采用 Saved/ENV03/VeilD3/Lab 的第三次试件。

CL-12 Veil01/Hold60 实机 f2704→2705，眼位漂移 0.001 cm，绳圈 80→134，桩顶 128→150。f3064→3065 绳圈 80→136。f3784→3785 有转镜，绳圈 106→168。f3420 同时复位，排除。首版 f116 曾出现整桩消失。

下表只列独立离屏实拍，按相同眼位分别取 C、D 的 0.07407 和原槽。沿视线回投 R26、Z103，取 29×9 框的 sRGB 码值亮度中位，系数 0.2126、0.7152、0.0722。红结框包含红布。MAE 为相对原槽同像素绝对差均值。C 是用 C 配方临时重建的对照。各帧停稳取样，覆盖切换序列，未代替连续游戏录屏。

| 眼位 | 绳圈 C / D / 原 | MAE C / D |
|---|---|---|
| Hold，f2704 | 87 / 136 / 134 | 53.7 / 14.6 |
| Back，固定 f3784 | 103 / 156 / 158 | 49.0 / 14.8 |
| High，俯 35° | 88 / 137 / 143 | 55.2 / 16.9 |
| Low，仰 5° | 90 / 124 / 130 | 44.0 / 15.7 |
| Knot，正对红结 | 47 / 98 / 102 | 50.7 / 11.8 |

Hold 顶面 127 / 144 / 150，木身上段 37 / 69 / 72，绳上方原内盖区 119 / 65 / 61。初入 0.05251 的 D 顶、木、绳为 145、69、136。回切原槽后与初始原槽三处中位相同。Park 采用 f1610，完全淡出仍能辨认胸、腰带、双脚与边缘绳圈。完整 32 帧见专树 Saved/ENV03/VeilD3/Lab/Shots，关键图如下。

[原槽](Hold_O.png) · [C 末段](Hold_C074.png) · [D 末段](Hold_D074.png) · [D 遮身](Park_D1000.png) · [测点顺序为顶、上木、绳、下木、内盖区](metrics.json)

## 范围与风险

保留单面逐像素受光半透明和 Moon 主光。用固定的 SkyFill、SleeveRim 方位与线性颜色近似补足前向通道的漫反射，随淡出衰减。按靶的原尺寸、材质 UV 和相机所在半侧限制前后层叠绘。剔除柱内 Z88/120 衬芯端面，估算视线穿出绳区的高度，压低穿出的木面和衬芯。没有增加网格、纹理采样、随机抖动、场景深度读回或全局灯。代价为透明材质新增法线点乘、视线投影与分支，包比 C 多 3273 字节，未测 GPU 时间。

透明自排序仍有局限。底座上方偶见小三角，背面绳沟较深，红结方向桩顶仍有亮差。低角测点的顶面被遮，应读作上木面。补光绑定 UE08 原灯，变换、缩放、灯位或材质 UV 变动须重核。

## 复验方式

仓库根目录 PowerShell 实物校验

```powershell
$items = Get-Content -LiteralPath Handoff/ENV03/VeilD/Moonlit.sha256
if ($items.Count -ne 36) { throw '清单应有 36 项' }
foreach ($entry in $items) {
    $digest, $relative = $entry -split '  ', 2
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $relative).Hash -ne $digest) { throw $relative }
}
Write-Output '36/36'
```

读回正式成品时，在本树建立独立空工程 Saved/ENV03/VeilDRelease/Stage.uproject（内容 `{"FileVersion":3,"EngineAssociation":"5.8"}`），按完整清单把 36 件复制到该副本下对应的 Content 路径。以该副本作为 UnrealEditor-Cmd 的工程，启用 PythonScriptPlugin 与 EditorScriptingUtilities，使用 `-unattended -nop4 -NoSound -NullRHI -NoShaderCompile -NoEOS -NoEpicPortal -NoEditorAnalytics -NoAnalytics -ini:Engine:[HTTP]:bUseNullHttp=True,[HTTP]:bEnableHttp=False -DisablePlugins=UdpMessaging,TcpMessaging,AndroidFileServer -run=pythonscript`，用 `-script` 指向本目录 [readback.py](readback.py) 的绝对路径。核对日志 ENV03 VEILD RELEASE VERIFIED 及副本 readback.json。脚本只读验证包，不保存 UE 资产。

原静帧重建仅用于外观对照。它从 35 件基线另建材质，不可替换已发布的成品。

在获准的离屏窗口内运行 PowerShell 7 的 replay.ps1，-EditorCmd 指向 UnrealEditor-Cmd.exe，-FitA 指向 CL-12/Saved/FitA。仅在全新 Saved/ENV03/VeilD_Check/Lab 运行，已存在则停。预览使用同目录 preview.py、opacity.ush、fill.ush 和相邻 Veil/opacity.ush。随后运行 python -B metrics.py，结果在 VeilD_Check 内。初次实拍用 Saved/ENV03/VeilD3 内同源脚本，交接版仅调整重跑路径及空闲检查。复跑序列化标识可能不同。
