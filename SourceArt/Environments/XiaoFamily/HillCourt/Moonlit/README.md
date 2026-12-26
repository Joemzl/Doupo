# ENV-02 · 萧家后山月夜修炼场

2026-12-27 · 场景美术 · M1 第一章 1-3 · 自测后待验收。制作人 PM-13 派单，任务基准 4fe20e0，工作树起点 71db884。首版回退点 034841b。独立关卡和靶子已释放，制作人合入，CL-11 接玩法和镜头，主美审构图，TA 复核材质。

![UE 5.8.4 出生视野，临时实例化一个活动靶](Review/Spawn.png)

## 客户端接入

[三岩位置与尺寸](CL-11.md) · [关卡原貌，无靶](Review/Clear.png) · [木靶近看](Review/Detail.png)

在 `/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit` 以恒等变换流载 `L_Moonlit`。使用非分区普通关卡，8 个环境网格、2 盏可移动方向灯、1 个无界后处理体。固定手动曝光，关闭物理曝光补偿。无角色、PlayerStart、固定靶、摄像机和玩法逻辑。外层主图保留玩法地面、三岩及圆周碰撞，避免叠加曝光或第二套主光。

`SM_TrainingTarget` 随客户端创建一次，默认 M_Grain。包围盒 (−26,−26,0) 至 (26,26,160) cm，原点在底心，红布朝 +Y，初始世界坐标 (0,−200,0)，牵引后 (0,130,0)。木柱带木纹、绕绳、红结、双条底座、铆钉和直径 52 cm 底盘。玩法碰撞另设。不要套用 ENV-01 烘焙偏移。

## 视觉与机位

遵循 [C 月下独练 v01](../StyleStudy/Concept/HillCourt_C_v01.png) 和 [GD-06](../../../../../docs/design/GD-06.md)，保留 Z=0、直径 1200 cm 的试摆尺度。实物树干与根系、片叶、草花、三岩和山坡院落构成三维近中景。星夜与雾海烘入半径 240 m 的环绕背景。画面无烘焙人物或木桩。

[12 组检查参数](Review/views.json) 采用 1920×1080、水平视场 68°。自由机位起点约 (45,815.74,286.12) cm，Yaw −90°，Pitch −14°，臂长 480 cm。锁定模拟用 580 cm，指向靶底上方 100 cm，八极崩前冲 50 cm。全部为 UE 编辑器离屏实拍。拍摄脚本临时放靶，退出未写回地图。

|阶段|自由|锁定构图模拟|
|---|---|---|
|出生|[初始](Review/Spawn.png)|[锁定](Review/LockSpawn.png)|
|拉近|[到位](Review/Pull.png)|[锁定](Review/LockPull.png)|
|前冲|[到位](Review/Rush.png)|[锁定](Review/LockRush.png)|

[眺望](Review/Vista.png) · [右转接缝](Review/East.png) · [左转接缝](Review/West.png) · [反向](Review/Reverse.png)

出生可同时看到弯月、雪峰、古树和暖灯院落，建议保留 −14°。锁定前冲时雪峰接近上沿。反向机位刻意置于三岩后方，岩石会遮住部分场地，实际缩臂由客户端测试。对照主工程 R1 的 M1_00015、00189，青衣与明地面有明暗区分，近身手头和桩重叠。更新后已压暗边缘、调整树冠和窗光、下移屋群、补坡地和近侧花草。新肩偏、角色暗部、斗气与接触点、贴边绕行及防穿仍待总装实测。本关卡不改镜头逻辑。

## 资产、自测和复跑

- **create-game-assets** 使用既有 AGE Studio / Genesis [ART-10 导出](../../ART10/HillCourt.glb) 的三岩原顶点和范围，按场地规格重建圆场。其余模型和纹理由本目录确定性脚本生成。未发云任务。主美 ART-25 的 HillCourt_Moonlit_Ridges_120_v01.png 用作正面远山，原图由项目 imagegen 生成，内部制作，发行授权另核。复跑优先查同树 HillCourt/StyleStudy/ART25/Matte，未合并时只读相邻 ART-25 工作树。输入哈希见[贴图记录](Review/textures.json)。
- 远景在 8192×2048 画布 x [2526,5256)、y [747,1387) 线性光域混合，保留两侧程序山层。月心 (4518,948)，半径 39，单独合成一次。左右边列 RGB 相等。地表 2048²，木纹与岩面各 1024²，四张 sRGB RGB 纹理通过 asset_report。[预览](Review/Swatches.png)。
- [Blender 5.3 读回](Review/blender.json) 核对 UV、顶点色与包围盒。[UE 资产清单](Review/audit.json) 核对 9 个网格共 236450 三角面，源与重载数一致，零简单碰撞，环境组件全部 NoCollision。6 个 UE 材质，纹理与材质随关卡目录交付。首版自动简化导致薄叶缺失，当前保留原三角面，关闭这些网格的 Nanite。[日志摘录](Review/validation.txt) 记录构建 0 错误，9 条 GLB 未内嵌材质的导入警告。导入后脚本逐个绑定默认 UE 材质，独立重载已校验。
- **camera-systems** 按上表分离自由跟随和锁定机位，验证可视范围、前景遮挡及反向接缝。动态平滑、探针及缩臂恢复归 CL-11。
- **performance-optimization** [采样结果](Review/perf.json) 来自 RTX 5060、UE 5.8.4、1600×900、UnrealEditor-Cmd -game、RenderOffscreen。独立 Probe 主图 Always Loaded 流载环境和单靶，VSync 关闭，t.MaxFPS 0，基准模式固定模拟步长，采集 840 帧丢弃前 180。平均帧耗 1.87 ms，P95 2.31 ms，P99 2.47 ms，GPU 平均 1.40 ms。单一静态视角低于 60 FPS 的 16.67 ms 预算。此项未覆盖完整游戏、打包平台、镜头运动或持续 30/60 FPS 复练。
- 干净工作树用 PowerShell 7 运行 [rebuild.ps1](rebuild.ps1)。依赖 Python 3.12、NumPy、Pillow、OpenCV、Blender 5.3、UE 5.8.4。按 textures → geometry → qa → readback → build → capture → probe → stats 执行。各阶段已单独运行。临时 GLB、纹理、Blender 检查文件、独立工程和 CSV 留在 Saved/Studio。正式目录只接收 Moonlit 下 20 件 UE 文件。Probe 仅供自测，勿拷入主工程。
