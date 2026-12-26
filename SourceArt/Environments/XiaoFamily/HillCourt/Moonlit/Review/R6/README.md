# ENV-02 后岩绕镜复验

2026-12-27 · 场景美术 · 基准 350198a · UE 5.8.4 · PM13 R6

沿后岩相机轨迹局部抬高低枝、叶簇和外缘叶片。三件网格在 geometry.py 共用同一高度变换，保持枝叶衔接，Z ≤ 1.35 m 和 Z ≥ 5.25 m 的点不动。主树上缘、庭院、岩石、地图、曝光、木靶和相机参数均沿用。红结由客户端处理。

| 实机机位 | 原图 | 修剪后 |
| --- | --- | --- |
| 中岩 135° 第 29 帧 | [靶前叶块](BeforeRock.png) | [人物至靶前无遮挡](Rock.png) |
| Audit 11 | [左缘](BeforeAudit.png) | [同机位](Audit.png) |
| 右岩 135° 第 29 帧（修剪后仅上沿可见叶尖） | [上缘](BeforeRight.png) | [同机位](Right.png) |

在 Saved/R6Game 独立复制主工程运行文件，先拍基线，再只替换下列三个包。按 PM13/R6 的 M1Replay、M1Audit 参数跑固定 60 Hz，绕岩使用 M1Rocks 960×540，审查使用 M1Clean 1280×720。比对两组原日志的眼位，逐条匹配绕岩 531 条和审查 19 条。M1Result PASS rocks=3、PASS audit=19。[三岩九组方位 27 张采样](Sweep.png) 覆盖 45°、90°、135°，每组第 29、40、59 帧。

- camera-systems 检查上述取景。以 531 条相机位置对源网格顶点求最近距离，树冠由 3.29 cm 增至 82.77 cm，叶片复验为 79.35 cm。此值仅衡量顶点距离。左岩 90° 第 43 帧仍贴近原树干区域，最近树木网格顶点约 6.7 cm，未逐帧验证自由绕树。
- create-game-assets 检查 Blender 5.3 读回 11 件 GLB 的包围盒、三角面、UV 与顶点色。UE 重新导入时沿用 build.py 清空简单碰撞并使用 SimpleAsComplex。复跑需用干净的独立 Studio 工程，已有同名静态网格会被复用。
- performance-optimization 核对 SM_Camphor / M_Bark 38,148 面，SM_Canopy / M_Crown 83,440 面，SM_LeafSprays / M_Spray 7,776 面，三者三角面数均未增加。无新增组件或材质。固定步长结果不代表 GPU 帧耗，未重测打包性能。
- 已释放两处 Moonlit 文件。制作人合入，主美复看，客户端在主工程复验自由镜头。
