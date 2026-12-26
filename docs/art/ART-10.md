# ART-10 · 自备四视图与后山灰盒试验

2026-12-26 · 主美 · 基准 [ART-09](ART-09.md) · 本次试验独立于正式资产。原画与四视图由项目侧提供，MagicLomix 只安排 Tripo 建模，场景在 AGE Studio 的工作流中调用 Genesis。

| 路线 | 已验证 | 验收边界 |
| --- | --- | --- |
| AGE Studio → Genesis | 创建独立工作流、编译、OAuth 模型调用、建场景、构建、检查和 portable 导出，Blender 读回通过 | 技术路径通过。仅为 1-3 萧家后山的灰盒测试，没有导入 UE |
| 项目四视图 → MagicLomix → Tripo | 项目渲染四视图，离线校验 5 节点、4 连线的工坊编辑请求，读回历史 GLB | 后续在工坊确认画布和 H3.1 成功回执，结算状态仍未知。H3.5 另见 [ART-12](ART-12.md) |

## AGE Studio 3.10.11 与 Genesis 0.2.10

![Genesis 斜视预览](../../SourceArt/Environments/XiaoFamily/ART10/HillCourt.png)

[可编辑场景副本](../../SourceArt/Environments/XiaoFamily/ART10/Genesis/) · [AGE 工作流定义](../../SourceArt/Environments/XiaoFamily/ART10/AGE.workflow.json) · [单文件 GLB](../../SourceArt/Environments/XiaoFamily/ART10/HillCourt.glb) · [尺寸记录](../../SourceArt/Environments/XiaoFamily/ART10/Dimensions.json)

1. 使用 `sparkn provider list` 核实 openai-codex 为 openai_chatgpt，source 为 oauth。项目目录为 `Saved/ART10`。通过 `sparkn tasks connect` 做准备检查。保留默认提供商设置，仅对本图的 Agent 节点显式指定 OpenAI OAuth 模型。
2. 新增全局工作流 `doupo-art10-genesis-probe`。开始节点接收 scene，Agent 节点调用内置 Genesis MCP，结束节点返回记录。该路径通过软件内 Agent 调用场景工具，没有验证逐个工具都可作为独立拖拽节点。
3. 修订 1 使用 `openai-codex/gpt-6.3-astra`。回执状态为 succeeded，实际只发现工具，插件返回 recommended=false，未建场景。修订 2 换为插件推荐的 `openai-codex/gpt-6.2-astra`，编译 diagnostics 为空，模型检查 source=session、recommended=true。完整运行 ID 为 `0af529e34efcec087f80aa828370819c8253b6c2a25170a20402ad1787bbc16f`。
4. 运行回执记录 project_create、modelling_validate、modelling_run_graph、write_mtlx_material、build_scene、inspect_scene、export_scene 与 export_scene_model(portable)。已独立检查构建入口、预览、场景源码和磁盘导出文件。斜视图可见圆场、木桩与后方三块岩石，前方留空。12 米为本次测试选值，正式尺度由玩法与场景岗位核定。
5. Blender 5.3 在空场景分别导入原始 glTF 和单文件 GLB。两次均读出 5 个网格、356 个三角面、3 个材质。圆场 12 × 12 × 0.24 m，顶面 Z 为 0。木桩 0.52 × 0.52 × 1.60 m，底面 Z 为 0。3 块岩石局部埋地。GLB 仅封装原 glTF 的几何缓冲区，未包含原生工程、完整碰撞交付或 UE 逻辑。无图像贴图。未验证植被、复杂地形、关卡镜头与碰撞。

原生工作目录为 `D:/Softwares/AGE Studio/genesis/scenes/Doupo_ART10_Hill_20261226_2131`。导出位于该目录的 `Portable/AGE-Scene-88534a6d-9c59-4f94-acef-ff35f7e0db35/scenes/scene.gltf`。项目内 Genesis 副本为源码留档，不要与原工程同时作为同一场景编辑。原生构建在同名 .builds 目录，执行回执在本机 `Saved/ART10/receipt2.txt`。未改正式地图或全局模型。

本机只读复核可使用以下命令。工作流定义和工坊文件均含本机绝对路径，跨设备时需核对。另跑场景会使用订阅并生成新工程，应另取唯一 scene 名和请求 ID。

```powershell
sparkn workflow get doupo-art10-genesis-probe --revision 2 --schema
sparkn workflow compile doupo-art10-genesis-probe --revision 2
```

## MagicLomix 1.4.7 与 Tripo H3.1

[工坊内核查指令](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/WorkshopCheck.txt) · [编辑请求](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Tripo.mutations.json) · [四视图](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/)

| 正面 main_view | 背面 back_view | 角色左侧 left_view | 角色右侧 right_view |
| --- | --- | --- | --- |
| ![正面](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/main_view.png) | ![背面](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/back_view.png) | ![左侧](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/left_view.png) | ![右侧](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/right_view.png) |

- 使用 [ART-08 造型副本（已清理）](ART-18.md) 的 LP_Sash，Blender 在第 1 帧隔离渲染 4 张 1024² 正交图。用于验证自带多视图接线，未新画角色或运行工坊生图。布结位于角色右前方，正面在画面左边。
- 从旧腰封配方核对目标端口及高模参数。新测试的编辑请求包含 4 个 input.image 直连 1 个 gen3d.image_to_high，目标为 sanqian:tripo-3d-h3.1，面数上限 80,000，UV、PBR、纹理开启。文件只含 mutations，需由软件内 Agent 通过 query_nodes 核对当前合同，在新画布创建返回的 relative_path 上应用。它不是可直接打开的 .artflow.json。未改工坊库、注册表或原配方。
- Windows 桌面工具登录失败，错误 1385。内置 CLI 的 `magicstudio chat --new-window --mode agent` 返回 0，但用户只看到欢迎页，未检出新配方或检查回执。未确认内置 Agent 收到请求。原配方三次失败记录出现 team_credit_limit。用户截图的免费积分选中状态及当时余额 3,469，无法单独证明该节点能用免费积分。
- 在 Blender 空场景读回 [ART-09](ART-09.md) 对应的历史 consumer.glb，哈希与历史 revision 一致。1 个网格、44,550 顶点、79,014 个三角面、1 套 UV、1 个材质，Color、NormalGL、ORM 均为 4096²。此结果只证明历史输出可打开。
- 接手时在 MagicLomix 的内置 Agent 中使用上方核查指令，确认独立画布 Doupo_ART10_Sash、四路接线、实时选中免费积分、Tripo 节点可用范围与预估消耗。若仅限团队、扣费不明或可能切换其他额度则停。条件满足后仅运行一次 m_sash，核对实际积分变化、作业 ID、输出路径和 GLB 几何。角色美术复查方向、布结、腰孔和比例。场景美术可独立接手 Genesis 样例，TA 后续验证 UE 集成。
