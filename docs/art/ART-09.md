# ART-09 · Codex 美术工作流入口核查

2026-12-26 · 主美 · 基准为 [PM-03 调研](WORKFLOW_RESEARCH.md) 和本机已有数据。核查对象是当前 Codex 会话及本机安装。只读检查，未发送 Agent 指令、启动生成、花费积分、上传、改配置、改配方或资产、创建场景、导入 UE。

## 结论与交接

| 路径 | 本机实测可达 | 软件内 Agent 或人工环节 | 当前边界 |
| --- | --- | --- | --- |
| Codex → MagicLomix 1.4.7 | PowerShell 可读腰封配方、连线、运行回执和全部 9 个文件 | 角色美术在工坊中定位原画布，用内置 Agent 复核选中版本，主美审图 | 已有高模可定位。当前会话未提供工坊专用工具，未验证外部驱动画布或重跑 |
| Codex → AGE Studio 3.10.11 通用库 | 通过 CLI 连接 Studio Edge，工作流功能 active，两条命令均返回空库 | 由库维护人确认已有 ID 和版本，或在另立任务后准备样例 | 没有可供 get、compile 实测的已保存工作流 |
| Codex → AGE Genesis 0.2.10 | 核实插件清单、MCP 声明和 Studio 内置运行包存在 | 场景美术在 Studio 能力库确认启用，在指定会话核对实际工具和项目身份 | 未验证已启用、会话连接、构建、导出或 UE 兼容性 |

当前 Codex 工具清单没有 MagicLomix、AGE Studio 或 age-genesis 专用入口。通用命令行和本地文件仍可读取。**已有腰封无需重跑即可核对产物。AGE 的空库不能用于判断 Genesis 是否有场景。**

## MagicLomix · 从腰封画布到已有文件

### 本机证据

- `Get-Command magicstudio` 定位到 `D:/Softwares/MagicLomix/bin/magicstudio.cmd`。`magicstudio --version` 返回 1.4.7 x64。顶层 `--help` 列出 chat、agent 和编辑器选项，未列出专用 artflow 命令。`magicstudio agent --help` 报 `spawn D:\Softwares\MagicLomix\bin\magiclomix-tunnel.exe ENOENT`，该路径的 `Test-Path` 为 False。此错误限于外部子命令，不能推断软件内 Agent 离线。
- 工坊根目录为 `%USERPROFILE%/.magiclomix/studio/artstudio/`。配方相对路径为 `workflows/flow_xy_sash05/XiaoYan 件5 腰封+钴蓝布结（图生四视图→Tripo H3.1）.artflow.json`。格式 3，配方 SHA-256 为 `F646B2B9A1EC8DACB7A0E5129C427F94515F4111B853F6924B927F1A3B30DD39`。
- 同目录 `runs/` 顶层 6 份记录，3 份 ok 为真。按目标和回执选取 `10fe3115-fda0-40eb-bdb5-ad5d07ea836f.json`，目标 m_sash，finished 且 ok 为真，9 个节点状态均为 succeeded。5 份输出回执均为 `reused=true`，不能据此计算一次新生成的价格或耗时。
- 配方 `bp.nodes` 共 9 个，`bp.edges` 共 12 条。逐项对比运行计划的输入路径和版本、5 个生成节点的内联提示与配置参数、12 组源节点及端口和目标节点及端口，均一致。

| 节点 | 类型与输入 | 对应高模端口 | 输出 SHA-256 前八位 |
| --- | --- | --- | --- |
| g_front | ai.image_gen，r_front + r_right | main_view | 532EFECA |
| g_back | ai.image_gen，g_front + r_back | back_view | 6B79A5C3 |
| g_left | ai.image_gen，g_front + r_left | left_view | 43AE9C38 |
| g_right | ai.image_gen，g_front + r_right | right_view | AFFD0DD4 |
| m_sash | gen3d.image_to_high，以上四路 | 最终高模 | 4BA808C8 |

四个 r_ 节点为 input.image。图像节点配置为 `gpt-image-2.5-flare`，四张回执对应的 PNG 文件头均为 2048 × 2048。高模为 `sanqian:tripo-3d-h3.1`，开启 UV、纹理和 PBR，关闭智能低模。面数上限 80,000。

**本机已有 GLB** 位于 `%USERPROFILE%/.magiclomix/studio/artstudio/assets/ai-generated/c2699deab1997785e91b635b8e2cdf86b5de80bd4a7964a67056476b66c8e5dd/consumer.glb`。路径取自配方的 asset_root 与 m_sash 回执的 output.relative_path。目录名和文件哈希不同。

用只读 BinaryReader 检查 glTF 2 文件头，声明及实际长度均为 15,270,956 字节，JSON 块 2,144 字节，BIN 块 15,268,784 字节，含头部恰好闭合。1 个网格、1 个材质、3 张图像，无外部图像或缓冲区 URI。图元模式 4，237,042 个索引对应 **79,014 个三角面**，与回执一致。含 POSITION、NORMAL、TEXCOORD_0。未做完整解码、试装或与现用 Blender 腰封的网格溯源。

### 只读复跑

以下 PowerShell 7 片段已执行。输出每条边，以及 4 张输入、4 张四视图和 1 个模型的完整哈希与绝对路径。输入比对 params.sha256，输出比对回执 revision。移动到其他机器时先确认资产库挂载和版本，不改写原配方。

```powershell
$ErrorActionPreference = 'Stop'
$root = Join-Path $HOME '.magiclomix/studio/artstudio'
$dir = Join-Path $root 'workflows/flow_xy_sash05'
$file = @(Get-ChildItem -LiteralPath $dir -File -Filter '*.artflow.json')
if ($file.Count -ne 1) { throw 'Check recipe selection' }
$flow = Get-Content -LiteralPath $file[0].FullName -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable -Depth 100
$rid = '10fe3115-fda0-40eb-bdb5-ad5d07ea836f'
$run = Get-Content -LiteralPath "$dir/runs/$rid.json" -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable -Depth 100
if (!$run.ok -or $run.flow_id -ne $flow.flow_id -or $run.target_node_id -ne 'm_sash') { throw 'Wrong run' }
$flow.bp.nodes | Select-Object id,typeId
$flow.bp.edges | ForEach-Object { "$($_.from.nodeId).$($_.from.portId) -> $($_.to.nodeId).$($_.to.portId)" }
$items = @(
    foreach ($n in $flow.bp.nodes) {
        if ($n.typeId -eq 'input.image') { @($n.id,$n.params.path,$n.params.sha256) -join '|' }
    }
    foreach ($r in $run.receipts) { @($r.node_id,$r.output.relative_path,$r.output.revision) -join '|' }
)
if ($items.Count -ne 9) { throw 'Check file count' }
foreach ($item in $items) {
    $id,$rel,$revision = $item.Split('|')
    $path = Join-Path $flow.asset_root $rel
    $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if ($hash -ne $revision) { throw "Mismatch $id" }
    "$id $hash $path"
}
```

### 软件内核对路径，仅本机说明支持

安装目录下 `resources/app/extensions/magiclomix-agent/resources/game-development-marketplace/plugins/magiclomix-game-development/skills/create-art-workflow/SKILL.md` 记录了以下入口。未在本次 Codex 会话中调用。

1. 角色美术在美术工坊按配方名选择原画布，核对 flow_id 和上述运行 ID。由内置 Agent 用 `magiclomix_art_plan.inspect_workflow` 查询目标 m_sash，按 `view=outputs` 查询五个输出节点，对照路径和 revision。
2. 用 `magiclomix_art_services.query_nodes` 核对三类节点的可用性及端口。不同版本先核对历史选择，避免把最新一次记录当作指定结果。
3. 编辑、固定历史输出、保存和 `magiclomix_art_plan.run_workflow` 均超出本次范围。若后续制作人批准试点，先在副本复核依赖，由主美确认四视图，角色美术核对积分渠道与实际执行范围。

## AGE Studio · 通用库与场景会话分开验证

### 已执行的 CLI 查询

本机 `Get-Command sparkn,age` 指向 `D:/Softwares/AGE Studio/SparkRuntime/`。在 Studio Edge 可用时执行，无需在命令行指定端口。

```powershell
sparkn --version
age --version
sparkn feature list --all --json | ConvertFrom-Json | Where-Object { $_.id -eq 'sparkWorkflow' } | Select-Object id,enabled,state
sparkn workflow list
age workflow list
sparkn workflow get --help
sparkn workflow compile --help
sparkn mcp --help
```

- Studio、Core 和 CLI 均为 3.10.11。功能清单中 sparkWorkflow 为 enabled=true、active。两次 list 都返回 `[]` 且退出码为 0。结论只适用于此次连接的全局工作流库。功能列表未列出 Genesis，插件状态需在 Studio 单独确认。
- **只验证帮助**。有指定 ID 后，可用 `sparkn workflow get <ID> --revision <N> --schema` 看 Start 输入，去掉 --schema 读取图，再以 `sparkn workflow compile <ID> --revision <N>` 取诊断。本轮无 ID，没有执行这两项或分享预览。
- `sparkn mcp --help` 说明 `--workflows` 可通过已有 Studio Edge 暴露保存的工作流，支持 codex 来源标识，有环境开关、登录和客户端配置前提。本轮未启动 MCP 服务或更改配置。该选项没有证明可调用 Genesis 场景工具。

### Genesis 安装证据与后续检查

读取 `%USERPROFILE%/.spark/plugins/managed/age-genesis/` 下的 `.spark-plugin/plugin.json` 得到版本 0.2.10，`.mcp.json` 声明服务名 age-genesis。Studio 的 `SparkRuntime/genesis/server.zip` 存在，大小 57,376,339 字节。未解包、启动或连接。

**以下仅据插件 README、skills/age-genesis-scene/SKILL.md 和 references 下 terrain、scene-authoring、unreal-delivery 说明。**

1. 场景美术在 Studio 能力库查看智能体插件启用状态。插件启用后由 Studio 在创建或恢复会话时连接每会话独立的 Genesis MCP。先核对实时工具清单及实际绑定的 projectDir，跨对话交接写绝对目录、构建目录和导出路径。
2. 后续得到指定工程后，用 project_open 绑定该目录。新建另需明确任务。程序地形、生态与道路遮罩、地标和植被属场景能力。场景改动后用 build_scene 构建，用 inspect_scene_batch 或 inspect_scene 核对视图。没有证据表明这些操作均为通用库节点。
3. 模型包由 export_scene_model 输出，portable 对应标准 PBR glTF，age 保留原生材质和植被约定，依赖 AGE Unreal 导入器。import_scene_ue 后台方式要求目标工程关闭，编辑器方式要求开启 Python 远程执行。TA 与客户端后续另验 UE 5.8 兼容性，本轮未操作。

**建议验收顺序**。制作人先按脚本复核腰封路径和哈希。角色美术下一步确认工坊历史选择，场景美术确认 Genesis 会话内的实际工具清单。若要验证跨软件自动化，需另有已保存的通用工作流 ID 和明确的场景目录，再验证两者之间是否存在调用关系。
