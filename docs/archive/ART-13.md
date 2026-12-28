# ART-13 · AGE 角色建模验证

> **白衣版历史记录。** [ART-18](../art/ART-18.md) 已清理旧资产。下文仅供复盘，原交付路径、迁移与修补步骤已停用。

主美 · 2026-12-26 · AGE Studio 3.10.11 / Genesis 0.2.10

[ART-09](../art/ART-09.md) 查了接入路径，[ART-10](../art/ART-10.md) 实跑的是后山场景。此次首次单独验证 AGE 能否接收项目的乌坦萧炎四视图并产出角色网格。四张 PNG 均逐一核对 SHA-256，与项目源图一致。未使用已有角色模型，未改 UE 工程或 MagicLomix 工作流。

**结论**　工作流能自动生成静态角色样件，适合看体量和装束。正式主角美术不通过，保留现有萧炎模型。当前没有验证到可直接接替 Tripo 的四视图建模服务。

工作流 · Genesis 源场景 · 静态 GLB · [Blender 读回数据](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART13/Audit.json)

静态试件正面

## 模型与工具

| 路径 | 本机核查结果 |
| --- | --- |
| 专用图生 3D | 当前工具中没有查到 Tripo、混元 3D、Meshy、Rodin，未见独立的角色图生网格或自动绑骨接口。无法核实可选模型 ID、四视图输入合同和报价。 |
| 工作流语言模型 | 实跑 `openai-codex/gpt-6.2-astra`，提供商类型 `openai_chatgpt`，登录方式 OAuth。负责理解参考、写建模图和场景代码。此次未调用单独的图生 3D 计费服务。不能由此推论 OpenAI 订阅包含 Tripo。 |
| Genesis 建模 | `modelling_run_graph` 消费建模图，可交付 GLB 或静态 Three 模块。本次采用 native 模块，再由场景导出 portable glTF。 |
| 现成资产 | `list_presets(kind="character")` 实测列出方块小狐狸、男性战术士兵、低多边形旅行者和 Quinn 四种现成预设，`search_assets` 按条件检索已有资产。未用于角色网格生成。 |
| UE | `uw.agent.asset-import-ops` 支持导入已有静态网格、骨骼网格或动画。Genesis 另有场景包导入。仅核对工具声明，未实际导入本试件。 |

Genesis 插件的 `skills/age-genesis-scene/recommended-models.json` 还列有 GPT-6.2 Sol、GPT-6.1 Sol、GPT-6 Astra、GPT-6 Sol、Claude Opus 5.5 和 5。这是语言模型推荐表，其余型号均未试跑，账号可用性未核实。

工具检索任务 `task_21c0e78a-7069-494b-a448-4e4f5af1b437` 核对本会话 84 个 MCP 匹配项。Hunyuan3D 的 11 个模糊命中是通用 UE 和插件工具。目录复核任务 `task_3f8ed400-bd09-4bb0-a54f-28732dd5244e` 未找到可枚举未挂载 Studio 扩展的入口。UE 插件清单不能代表 Studio 全部扩展。以上结论仅适用于本机当前会话。

## 复核方法

1. 在 `Saved/ART13/References` 放入 01_front、02_back、03_left、04_right 四张 PNG。工作流定义中的本机工作目录需要和 References 的父目录一致。
2. 用 `sparkn provider list` 核实 OAuth 提供商。用 `sparkn workflow get doupo-art13-character-pilot` 和 `sparkn workflow compile doupo-art13-character-pilot --revision 1` 检查工作流。初次手动任务在模型检查的审批答复处失败，已取消。实际采用独立工作流，编译检查通过后执行一次。
3. 入口 `codex`，请求 `doupo-art13-t1`，输入场景名 `Doupo_ART13_Wutan_Test_20261226A`。本机独立场景保留在 `D:/Softwares/AGE Studio/genesis/scenes/Doupo_ART13_Wutan_Test_20261226A`。复跑需要使用新场景名和新请求编号，会消耗订阅用量。
4. 建模运行 `cc92c3b0f1ab4e93b933926b3bb00a98` 的 `report.json` 记录成功。主体图有 29 个 Mesh、29 个 UVProject、7 个 Merge 和 6 个 Material 节点。主体模块 3,716 个三角面，完整导出数据另计。
5. 工作流运行编号 `0c56f529c888f77648368efb2cb3f885490d4ab23264e4b978cbca545d4e9eab`，状态 succeeded。AGE 返回 96 个通用建模算子。工作流执行了建模图校验与运行、构建、单视角检查、一次修正、多视角检查和 portable 导出。宽袖、衣片、布结、五官和发束由场景代码补建。
6. 原包在 `Saved/ART13/Wutan_Test_20261226A/portable/`，高约 1.745636 米。工作流输出的 `Wutan.gltf` 已移除环境灯并校准纵向比例。将配套二进制数据原样封装为单文件 GLB。Blender 5.3.0 分别导入纯角色 glTF 和 GLB，核对下列统计一致。正面预览只加了检查用灯光及相机。

## 美术与技术验收

- 全身 12,546 个三角面、82 个网格对象、15 种材质，脚底 0 米，高 1.745 米，臂展 1.606 米。82 个网格均有 UV，未检查展开重叠。内嵌图片、骨架、带权重网格、动画均为 0。
- 交领、宽袖和右侧蓝结在全身视角可辨。背面和侧面可见发束间露出头皮，裤腿穿出侧袍。肩袖交界和腰封边缘不齐，脸型、指节、布褶与原画有明显差距。只可用作静态比例参考。
- 建议继续以 AGE 验证场景和占位资产。正式角色沿用现有源模型，角色美术负责造型、拓扑和贴图，TA 负责绑定、蒙皮及动作验收。专用建模保留 [ART-12](../art/ART-12.md) 路径，费用归属独立核实。若后续 AGE 新增图生 3D 服务，再用同一套参考图复测。
