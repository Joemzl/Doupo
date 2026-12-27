# PM-28 · B03b 角色装配约定

萧炎 · 少年期 · 青衣，第一章 1-3。制作人、主美、角色、动作和 CL-12 共同取 [B03b](Wear03.md) 6f61a44。**右裤内外两处可移交第 3 步装配复验**，保留 6 mm 尾带、右 12° 左 18°、现有手面和 39 键。右裤这两处暂不需重裁。上身可做独立区精修准备。侧衩、横跑衣摆另列，整角待复验。主美新 Zone 交叠、扩边和小面由角色岗修复后再烘焙。背面补光属于第 4 步单独审查。

## 给角色岗的可复算接口

1. 以 7b34449 的 QY_01_FitB_Study.blend 为未处理副本，核 SHA-256 `dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e`。按 Hem04 约定 soft → relief → replace_trial 一次。在此基础上只调用 [wear_p1.py](../../../../../../../../Tools/TechArt/TA10/wear_p1.py) 的 hem_release 中尾带段及 pants_trial。若从 TA 本树完整运行，只设 TA10_PANTS=1 并调用 hem_release 一次，已含前三步。不要在已导出的网格上再调用。
2. TA 尾带位移写入所有键含 Basis，右裤外侧补原控制 Spread_R 和 Lift20_R，内侧对全部键同步收回，权重、点序、面序和骨名不改。局部函数使用毫米，Blender 网格是米。QY_Trouser_R 的面 20700 及其相邻内侧回折不能再做一套同向纠正。前摆白边复验先看 R086–090、S030、D007。若需修形，另交同序 Basis 和有变化的完整键、受影响顶点及面号。不要重用未改裤的试件来判断尖片。
3. 同版上身只从 ART-29 cdb4572 `face_wear.py` 取一次 prep/color。使用原 UVMap，保留 B02 手色。禁叠 TA 旧眼色。面颈肩与四肢外观改动和 UV 调整分开回传。正式重拓扑要重新采样键、权重、手部接触和全动作。
4. TA-10 工作树下 `Saved/TA10/BWear/Wear/Review03b` 的 PNG、MP4、review.json 和 checked.json 均对应同一 SK。D013、R137 与 Review02 使用相同相机、帧号、动作相位。03 无 b 为废弃内测。FaceP1b 是同网格静态三通道。第 3 步只审几何和实可见性，未套测试材质。离屏原片 609 帧已逐张核 CRC、IEND、完整像素与视频解码。

## 技术意见

- 右裤内侧原 D013、R137 的伸出片均命中 QY_Trouser_R，有共同面号 20700，独立于近绕的外侧挤压。03b 原视角大尖片收回，放大有少量细碎边点，不等于原裤片已重拓扑。近绕 66、82、95、108 左右 428 个压缩姿态对前后摆、两补边、尾带与双裤的交叠记录为空。D69 208 ms 尾裤也分离。
- R088 与 S030 白边弯折仍可见。Wear04 f678 是锁定 W+A 后实际前闪，前摆白条在游戏尺度极短，近看仍有交叉和破边。当前仅右裤局部过关，不以着色掩盖裁片。后续动作的支撑、前摆和侧衩继续在同版复验。

## 可复现顺序

在 TA-10 工作树根工作，照 Wear.md 和 WearProof/README.md 准备 B01 隔离工程、116 项 pins、已编译 Preview、Arm18、Arm16、Circle、TrialB/compressed.json 与 TrialB/C3。基准文件版本固定，禁读取废弃网格。以下脚本都在 Tools/TechArt/TA10。暂存目录指本树 Saved/TA10/BWear。所有 Blender 调用用 5.3 后台、工厂偏好、离线、禁自动执行、异常退出码 1。UE 5.8.4 使用 Wear/QYTest 隔离工程。

- 独立进程运行 `python fit_c3.py <Blender绝对路径> <UnrealEditor-Cmd绝对路径>`，分别仅设 TA10_HEM=12、TA10_HEM=14（反例）、TA10_PASS=1、TA10_TURN=1。各自输出到新目录 Hem12、Hem14、Pass、Turn。以本次生成的成套文件做复验，已发二进制按清单校验。未使用的环境变量清空。TurnProbe 只为标定。
- 设 TA10_PANTS=1、TA10_SKIN=FaceP1，Blender 后台运行 wear_skin.py。只读 ART-29 的 face_wear.py，校验后使用主网格绑定的两张 Color 图，排除动作库带入的同名副本。B03b 使用 face_wear.prep 和 color，手、指、前臂沿用 SkinD 原编码。调用 fit_mesh.assemble 一次，FBX 以原骨架导入。UE 执行两次 `-run=pythonscript -script=<wear_ue.py绝对路径> -nullrhi -NoShaderCompile -unattended -nosound`，首导后必须退出重开。先做此项再换场景副本。隔离工程不能已有同名 SK。
- Blender 延用 TA10_PANTS=1，依次跑 wear_circle.py（传 -- --hem04）、wear_probe04.py、wear_hem.py、wear_ray.py、wear_pass.py、wear_sideview.py，wear_side.py 另设 TA10_PASS=1。使用同钟 UE 冷读骨姿回代。不是 GPU 顶点截获。右裤修形不碰五指、手面和骨链。
- 向临时工程 Content 同路径加入已验动作（含四条 Circle、TurnProbe、Hem12、Pass），UE 使用 `-AllowCommandletRendering -RenderOffscreen -NoTextureStreaming -unattended -nosound` 替代 NullRHI 参数，先跑 wear_face.py 后跑 wear_review.py。固定 UE03 技术光照，Review03b 为预览证据。每张 PNG 按 IEND 截止并查 CRC，按 H/R/B/D/S/P 六前缀分别运行 `ffmpeg -framerate 30 -i H%03d.png -c:v libx264 -pix_fmt yuv420p -crf 16 H.mp4`，用 wear_decode.py 完整读回。
- 首屏另在临时工程按 UE08/Moonlit.sha256 换齐 35 场景包，TA10_MATERIAL=1 运行 wear_player.py。仅在组件对照试用两种材质，未发布材质。镜头来自 CL R584 Near60 f30，位置 (85,767.227,244.026) cm，偏航 −90°、俯仰 −14°、水平 83.9329°、1280×720。离屏后处理比游戏画面暗，不以亮度作 PIE 验收。
