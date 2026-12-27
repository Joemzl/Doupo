# VFX-03 · 八极崩出力对照

PM-28 后山独立小样，试接候选 B。**单文件交付 5631214，已释放给 CL-12**。A 保留原效果。主美看近身遮挡和出力方向，制作人选版，客户端同版复验。未作正式验收。未动三拳、牵引、时钟、位移、判定和共用资源。

[原速及慢放对照](B4.mp4) · [首拍放大](Compare.png) · [CL 接口、SHA-256 与补测清单](CL.md) · [独立 UE 原图](UE/)

## 怎么看

- 原片为 CL-12 Wear3 玩家 0ed70bfc 与侧面 118bc17，aaf6e32 dirty=1，萧炎 · 少年期 · 青衣试穿 B，307af89 前摆，UE08 月夜。本次只取第 15 轮 f840–899。f851 吸掌到位断线，f869 八极崩 Hit、Chain 同帧。上轮三拳不并入本轮。该拍人物离桩心 170 cm，右腕 (3.235,321.546,121.021)，冲击中心 (0,261,117) cm。
- B4.mp4 共 345 帧，30 Hz，11.5 秒，静音。原速、1/5 速、1/10 速局部、定格、原速。左列 Wear3，右列在相同帧上以滤色方式叠加独立 UE 渲染的新增层。只替换 f869–871 的显示，未改上游文件。合成没有真身深度与完整 HDR 后处理，不能作为客户端集成实拍。原片在 CL-12 工作树 Saved/CL12/Wear3 中。
- UE/ 下为独立场景引擎抓帧。深色圆柱、手与前臂占位，按 Wear3 f869 两个机位放置。A/B 使用相同旧版 NS_Impact、M_GroundWave 与入射参数。B33、B67、B100 依次为 33、67、100 ms。B_again 为再次出招，Miss、Interrupt、Reset 为对照。Layer0–2 是跟随 f869–871 原机位的单独黑底出力层。截图按相位采样，不当作实时性能数据。
- [侧面 A](UE/Flank_A.png) 与 [侧面 B](UE/Flank_B.png) 中，短痕从拳前起，第二条略靠前，先后向靶面缩收。桩面原爆点和地波保持原位。两道短痕会与原有放射线局部重叠，侧拍识别改善最明显。[越肩 A](UE/Player_A.png) 与 [越肩 B](UE/Player_B.png) 仅拳缘补一点金色，原速差异小，避免抹掉拳面。建议保留这档衰减，主美看跟拍后再选。
- [空崩](UE/Flank_Miss.png)、[打断](UE/Flank_Interrupt.png)、[复位](UE/Player_Reset.png) 无三层残留。此处为独立摆位开关，事件另经 C++ 路由测试。仍需 CL 在同一干净版本复验背向和超距空崩、远端合法命中、连续两招、首帧、活跃期 F5、打断、近距、H 及重复事件。

## 边界与证据

| 项目 | 本机结果 |
|---|---|
| unreal-niagara | UE 5.8.4，沿用原 NS_Impact，增一个无碰撞双面加法平面和专用 MID。与 3e0d5fe 比较，Content/Doupo/FX 只新增 M_BurstPalm。NullRHI DataValidation 明确列出该材质有效，0 错误 0 警告。 |
| game-feel | MSVC 14.44，C++17 /W4 /WX。原 Router 与 [出力状态](../../../Tools/VFX/VFX03/B4/BurstPalm.h) 联测，30/60 Hz 只活跃 3/6 个采样。验证同一 Hit 去重、普通拳及掌击不启动、Miss 不启动、投影过短跳过、远端封顶、回拨、旧轮、到期、Interrupt 与 Reset。 |
| performance-optimization | 不加 Niagara 系统或粒子。最多一个 Plane，52×24 cm，只在实际命中的前 90 ms 使用。1280×720 独立气痕层 RGB 最大通道大于 8 的像素数，跟拍 92→81→44，侧拍 429→328→205。为发光覆盖粗测，非 overdraw 或 GPU 时间。客户端同版帧耗未测。 |
| 编辑器 | D3D12 离屏静音完成 24 张，退出码 0。启动仍有 13 条 LogAutomationTest Condition failed，位于预览脚本前，未屏蔽。见 [空工程对照](../../../Tools/VFX/VFX03/StartupCheck.md)。本机 Preview/Saved/Logs/VFX03Lab-backup-2026.12.27-16.31.40.log 校验前缀 c14552c1cd5566a2。 |

## PM-28 · Join02 首帧复验与合样准入

特效岗与制作人同意拳前气痕进入正式合样。此次为青衣试穿 B03f（`official=0`），成衣仍待同版复验。主仓 `Saved/W/CL-12/Saved/CL12/` 下各组的 `Side30.log`、`Side60.log` 与同名目录原帧对应，以下帧号按 30 / 60 Hz 排列。

- Veil01（`bcd06ae`，`79d16540` / `c78d9701`）已预热 6 帧，首次崩 f869 / f1738 命中，气痕晚一帧至 f870 / f1739 才可见。Join01 零增益常驻试验首帧可见，但清理检查失败，已撤回。
- `dbcd52e` 改在实际投影机位前方 150 cm、加载遮罩下预热 6 帧，结束即隐藏。Join02（`27c81cc`，`71a41948` / `c9ccbf0d`）首次气痕与命中同步，f869 / f1738 上道气痕亮点由 2 / 3 增至 57 / 59（1280×720 原图，零起算 x=658–673、y=324–327，R > 150）。保留 90 ms，f872 / f1744 收净，未提前结算。
- 成衣同版按命中事件对齐复拍。极近 f980 / f1960 仅抑制气痕，远端合法命中 f1040 / f2080 保留。背向 f1100 / f2200、超距 f1160 / f2320 空崩均查气痕、爆点、地波全无。f1220 / f2440 命中后在 f1221 / f2441 用 F5 清空。转招从 f1400 / f2800 命中起查，f1402 / f2804 后闪被拒，f1403 / f2806 气痕自然到期，f1407 / f2814 后闪接入时查剩余爆点与地波清除。

## 在 VFX-03 树复现

准备 git LFS 实体与 [VFX03Lab](../README.md) 的编辑器模块及预览素材。首次空树执行其 Build.bat 和 BuildLab.ps1 两步。已有预览工程直接用下面命令，使用分配的离屏窗口。生成只在预览工程进行，已交付包不覆盖。UE 重新保存可能产生不同 GUID，试接请取 5631214 原包。路径均从本工作树根起。

~~~powershell
$cmd='D:/Softwares/Epic Game/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$proj=(Resolve-Path Handoff/VFX03/Preview/VFX03Lab.uproject).Path
$d=(Resolve-Path Tools/VFX/VFX03/B4).Path
$flags=@('-WaitMutex','-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities','-NoRestoreOpenAssets','-NoLoadStartupPackages','-NoScreenMessages','-NoCrashDialog')
& $cmd $proj @flags -NullRHI -NoShaderCompile -run=pythonscript "-script=$d/author.py"
& $cmd $proj @flags -RenderOffscreen -NoTextureStreaming -windowed -ResX=1280 -ResY=720 "-ExecutePythonScript=$d/stage_b4.py"
& $cmd $proj @flags -NullRHI -NoShaderCompile -run=DataValidation
python -B "$d/reel.py" ../CL-12/Saved/CL12/Wear3
~~~

合成依赖本机 PyAV、NumPy、Pillow、微软雅黑和两支原片，已交付成片可直接查看。事件测试在本树 Saved 下独立临时目录通过开发者命令行编译 [test.cpp](../../../Tools/VFX/VFX03/B4/test.cpp)，使用 `cl /nologo /std:c++17 /W4 /WX /EHsc /MT 绝对路径\test.cpp`，运行 test.exe，退出码 0。
