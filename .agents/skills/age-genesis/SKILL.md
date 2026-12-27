---
name: age-genesis
description: 用于 Doupo 场景美术在 AGE Studio 内调用 Genesis 建场、核查工作流与实物、保存原生场景和 portable 导出、验证 Blender 与独立 UE 地图。适用于新场景或既有灰盒复核。
---

# AGE Studio 与 Genesis 场景制作

确认任务是灰盒、正式场景还是只读复查。复查原件直接走「核实产物」，不运行生成。按[场景概念图要求](../../../docs/art/ART_PIPELINE.md#场景概念图)确认地点、区域、剧情状态、主图、玩家机位与布局。灰盒只验空间。后山[月下独练 C](../../../docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)已定方向，另核出生、近身机位和活动木靶净空。

## 预检

- 在独立项目工作目录检查 `sparkn provider list` 和 `sparkn tasks connect`。核实任务授权的个人订阅、实际提供商、连接及模型权限。历史样例用 `openai-codex`、`openai_chatgpt`、`oauth`。OAuth 只说明认证方式。若渠道或额外费用不明，先核对当前可见用量和权限，只暂停受影响的调用，报制作人并继续离线工作。不得切换付费渠道、修改全局设置或改用本地替代品交差。
- 本机 AGE 3.10.11 通过运行中的 Studio Edge 访问全局工作流库。可先查 `sparkn workflow --help`、`sparkn workflow install --help` 和 `sparkn workflow run --help`。以下只检查[历史工作流](../../../SourceArt/Environments/XiaoFamily/ART10/AGE.workflow.json)的已安装版本。`--schema` 只列开始节点输入，去掉它再核对全图、模型、提示和 `execution.workDir`。

```powershell
sparkn workflow get doupo-art10-genesis-probe --revision 2 --schema
sparkn workflow get doupo-art10-genesis-probe --revision 2
sparkn workflow compile doupo-art10-genesis-probe --revision 2
```

- 新任务使用独立工作流或另存修订，核对绝对工作路径、唯一场景名和请求 ID。图结构为开始节点接收 `scene` → Agent 节点调用内置 Genesis MCP → 结束节点返回记录。替换样例中的灰盒提示、输入和目录。按实际任务写明尺度、摆位、布景、活动物件拆分及导出需求。不得直接运行旧探针作为新场景。
- 确认要保存到全局库后，以 `sparkn workflow install <新工作流文件>` 保存修订。即使有编译错误也可能保存。用上面的 `get` 与 `compile` 换成本次 ID 和修订复核。编译无错误后核对当前会话与插件推荐状态。历史修订 2 使用 `openai-codex/gpt-6.2-astra`，检查结果为 `source=session`、`recommended=true`。核实当前确有 `project_create`、`build_scene`、`export_scene_model` 等工具。
- 仅在授权范围内调用 `sparkn workflow run <新ID> --revision <修订> --input <含scene的JSON> --request-id <本次请求ID> --wait --summary`。保存回执、工作流定义、修订、模型、请求与运行 ID、用量。相同请求 ID 和输入可关联同一次运行，`run` 有创建作业的能力，禁止用于只读复查。超时或状态不明先查本次记录和磁盘。只读核验可重复。再生成前核实原运行终态、授权与剩余额度，使用新场景名与请求 ID。

## 核实产物

旧件可在仓库根目录离线查验。修订 1 只有工具发现记录。修订 2 交付的是旧灰盒。库中 `Genesis/` 为源码与构建配置副本，`HillCourt.glb` 由 portable glTF 重封。原生构建 `.builds` 和 `Saved/ART10/receipt*.txt` 仅在原工作机留存。以下只验证该 GLB 与归档样本一致。

```powershell
$hash = (Get-FileHash -LiteralPath SourceArt/Environments/XiaoFamily/ART10/HillCourt.glb -Algorithm SHA256).Hash
if ($hash -ne 'B26AB2DAFE731EC7FBAFCAF7178933FD59CF90022C9888334BDDAE1BE08CB2B9') { throw 'ART-10 GLB 与归档不符' }
$hash
```

1. 从该次回执追踪建场、建模与材质、构建、检查、预览及 portable 导出。核对场景名和实际路径，保留原生源码、材质及外部依赖、对应构建入口、预览、导出包和摘要。[ART-10](../../../docs/art/ART-10.md) 修订 1 曾显示成功却只发现工具。缺少实物时记录卡点，继续核查，不能验收。
2. 保持单一编辑源，从独立副本重开原生工程，用 Blender 空场景读回 portable glTF 及其缓冲区和贴图，或核对完整 GLB。检查轴向、单位、地面高度、枢轴、网格、材质槽及纹理。若有精修，标明实际来自 Genesis、沿用旧件和本地调整的部分。仅借旧灰盒尺寸或岩石包围盒，不能认定新场景由 Genesis 制作。
3. 在独立 UE 环境地图按米转厘米核对尺度和材质，实测遮挡、可走区和性能。与主美按相同机位对照主图、灰盒和实机，交 TA 核材质与导入，交客户端在玩法地图验碰撞、镜头和事件。[ENV-01](../../../Handoff/ENV01/README.md) 的 12 米圆场、五个网格、三份材质仅适用于该无贴图试件，旧检查图来自 Blender。后续机位和净空以当前任务为准。
