# ENV-03 · 萧家后山 / 修炼场 / 月夜

第一章第一关 1-3，工作树基准 8c17381。**[A01 本轮 Genesis 实物与复核入口](A01.md) 已完成一次运行，待验收，勿重复提交。** [月下独练 C v01](../../StyleStudy/Concept/HillCourt_C_v01.png) 确认视觉方向。主美以漫画 P226、228 为练功与弯月依据，山下灯火为设计补充。用户于 21:36 确认个人 OAuth 及本机 Genesis 权益，制作人已放行 A01。以下为放行前预检记录与空白模板，现行坐标见 A01。未复用 709ebc1 的地图、角色或场景。旧灰盒只作文件链路反例。

## 历史预检 · 本机实测 · 2026-12-27 北京时间约 21:19

| 来源 | 实测 | 边界 |
| --- | --- | --- |
| AGEStudio.exe 文件版本、Sparkn 帮助 | 均 3.10.11，现有 Edge 可响应 | 未启动新服务、登录、改连接或调用 UE |
| SparkRuntime/runtime/feature-plugins/age-genesis | lazy-tools.json 列 66 项，包括 project_create、project_open、modelling_validate、modelling_run_graph、write_mtlx_material、build_scene、inspect_scene_batch、export_scene、export_scene_model，后者有 portable / age 两种 profile | runtime.json 包装清单 0.1.0，随附 genesis/server.zip 内 AGE Genesis (lite) 清单 0.1.14。ART-10 文档记录的 0.2.10 及旧导出 SDK 0.2.4 均不能证明当前会话运行版。feature list --all 无 Genesis 单项，待会话实际发现工具 |
| sparkn provider list | openai-codex，type=openai_chatgpt，9 模型，source=oauth。当前默认 gpt-6.3-astra | 认证路径可见，未显示个人或团队结算归属。未改默认值 |
| sparkn tasks connect 指定本目录及 openai-codex/gpt-6.2-astra | gateway、runtime、project、model 均 ready。model_call 为 unverified，code 为 model_call_not_probed | 仅检查绑定和本地认证前置，不产生付费探测；当前会话推荐状态、服务端模型权与实际扣量未核实 |
| Codex 官方客户端用量 | 个人类型订阅，普通用量可用 | 仅指该客户端当前工作区。未取得 AGE 的 OpenAI OAuth 所属工作区类型，无法证明这两处共享同一份个人额度 |

## 历史预检 · 订阅归属补查 · 2026-12-27 北京时间 21:32

**结论：本机程序建模路径有实物支持，个人订阅结算仍待核对。** 暂不提交。缺两项证据，不要求预估精确扣量。

1. AGE Studio → 账号 → 设置 → 模型。供应商区域的 OpenAI OAuth 已启用，展开可见已启用的 OpenAI Codex GPT-6.2 系列。额度区域仅列 AGE 体验额度、司内额度。这里没有展示该 OAuth 的个人 / 团队工作区，也没有把任一额度栏与此供应商绑定。不能凭并列展示认定扣司内额度，也不能凭 OAuth 认定扣个人套餐。需要该连接已有的个人工作区类型及“使用 ChatGPT 套餐”提示，或对应的官方工作区用量归属记录。只核类型，不交账号标识。
2. AGE Studio → 场景搭建 → Genesis。账号菜单可见“员工账号”，设置页管理场景目录。随包文档说明场景工具可通过 Studio 的员工身份核验，云资产检索为另一条能力。员工身份核验与 OpenAI 模型路由分开。所查界面和随包资料没有标明本机建模、隔离检查和 portable 导出是否另扣员工、团队或体验积分。需产品方已有权益说明或对应工作区的服务范围确认这几项不另扣费。未进入司内额度中心、未查询身份资料、未触发登录或付费探测。

[OpenAI 认证说明](https://developers.openai.com/codex/auth)列出 ChatGPT 订阅登录和 API 密钥两条路径。[第三方应用套餐使用说明](https://developers.openai.com/siwc/ui-ux-guidelines)区分适用请求的 ChatGPT 套餐和应用自身服务收费。两份文档均未认证此 AGE 连接或 Genesis 权益。

### 旧作业实际用量来源

只对历史 ART-10 修订 2 的本机 events2.txt 末次 run_finished 与 receipt2.txt 关联，未累加重复快照。唯一记用量节点为 scene，实际模型 openai-codex/gpt-6.2-astra；run.usage 与该节点 usage 完全一致。普通输入、缓存读取和输出有量，缓存创建未记量。结构化记录没有第二个模型节点、结算工作区或收费字段。仅证明工作流记录的模型用量，不能排除插件侧单独计费。ENV-03 尚无运行或用量回执。

### 程序建模和云资产的边界

依据安装包 SparkRuntime/genesis/server.zip 内 README.md、SCENE-DELIVERY.md、随附 feature-plugins/age-genesis/lazy-tools.json 及历史产物，复查时不执行入口。

| 步骤 | 执行位置与证据 |
| --- | --- |
| 新建和建模 | 本机 MCP 在独立工程写 src/scene.ts 和配置。modelling_validate、modelling_run_graph 使用 Lite 节点算子，保留图、报告和加载模块。旧图实际为两个 Cylinder 和一个 Icosphere。write_mtlx_material 的 model 是表面着色模型枚举，可直接用常量或 MaterialX XML，无需再调用生成模型 |
| 构建和预览 | build_scene 使用随包 SDK 编译本机工程，inspect_scene 对最近构建隔离渲染。旧构建 dependencies.json 的 offline 为真，asset-validation.json 的 source.assets 为空，源码入口未见云材质或云 HDRI 加载。场景预览可回传给 Agent，仍可能计入该模型输入。离线构建能力不等于工具免身份核验 |
| 导出 | 随包 scene-delivery 和 scene-export-sdk 执行导出。指定本地候选目录及 portable 输出，保留关联文件，不执行自动 UE 导入。旧件的摘要与警告见下文 |
| 另行服务 | MCP 支持云模型、云材质、HDRI 搜索及导入。随包说明的默认策略为模型按上下文自动、材质开启、HDRI 关闭。默认允许检索不代表本次已检索。未看到上述程序路径强制租用素材或调用第二个生成模型的要求，也未核实云资产价格和授权 |

**放行后仅限已授权的场景设计与布局。** 工作流另存副本应明确仅用本机节点图、常量或自写 MaterialX、随包 SDK 和已核准的个人订阅 Agent。禁用云检索意图，跳过 search_assets、inspect_asset、import_asset、云材质/HDRI、第三方生成及采购；不修改全局设置，不代填用户授权理由。若插件要求额外登录、云资源、切换渠道、积分或结算不明则停止。project_create 明确 parentDir，后续明确 projectDir，导出显式指定 outputDirectory，均指向已核准的独立位置。禁止传仓库、漫画原件或账号资料。

## 原始模板与历史预案（不用于重跑 A01）

1. 仓库根目录运行下列只读检查。只需 Python 3，输出为模板、参考图摘要及设计复算。核对 [输入模板](request.template.json) 的 views、layout 仍为空，清单内 clearance 为 GD-08 首轮口径。[交接与取证表](Views.md) 分列接口及待测项。
2. 另存 [独立图](ENV03.workflow.template.json)，不覆盖草案。场景名、工作流 ID、请求 ID 已分开预留，本机未见同名原生场景，尚未核共享库重名。审批后只在准许的独立空目录填绝对 workDir 和当次已核模型。工作目录不能自动约束 Genesis 原生落盘位置，先确认源、同级 .builds 和导出均在获准位置。views、layout 填审核后的机位、拆件和必要设计描述，不给 Agent 仓库访问路径。无权落盘或调用时停止。
3. 获准后才安装新 ID，按实际修订 get 全图并 compile，核模型推荐、工具和 diagnostics。记录图与输入 SHA-256，提交时仅 input 对象传给开始节点，requestId 单独传。超时先查同一请求终态与磁盘，禁止重试造单。新一轮改场景名和请求 ID，同步更新检查所用的请求副本。填 [回执模板](receipt.template.json)，另存脱敏执行证据、修订、实际用量和返修。空值表示未核实。
4. 保留原生源、材质与依赖、匹配构建、A/B 预览、完整 portable 包和警告。以实际构建报告所在目录为 BUILD，不能盲信 latest.json。对照本次 runId、场景与工程 ID、源码摘要、时间及预览来源。独立副本离线重开源场景和构建，核对资产依赖及实景。脚本不运行入口、不验证画面、不证明可重开。格式变化时人工复核后适配，禁止跳过缺件。

```powershell
$w = "SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03"
python -X utf8 -B "$w/check.py"
# 新场景落盘后再传三个本地目录
python -X utf8 -B "$w/check.py" --files SOURCE BUILD PORTABLE
```

## ART-10 历史证据复查

只读旧 receipt.txt、receipt2.txt 和已落盘实物。[ART-10 记录](../../../../../../docs/art/ART-10.md) 修订 1 虽 succeeded，仅发现工具，6.3 未获推荐；修订 2 的 6.2 当次获推荐，runId 以 0af529e3 开头，有建模、材质、构建、检查和导出回执。旧图只参考 start → agent → end 接口，未调用旧图或沿用旧任务。

本机旧场景 Doupo_ART10_Hill_20261226_2131，原生场景同级 .builds 中构建 2026-12-26T13-33-42-950Z-7765f45e，斜视 scene.png 在另一 inspection 目录。旧件专用 `--art10 --files SOURCE BUILD PORTABLE` 实测入口、app.js、源 scene.ts 快照、构建与 portable 源码摘要、清单 7 文件及 glTF 依赖通过。5 网格、3 材质，9 条警告、0 遗漏项；普通 glTF 未还原世界遮蔽、碰撞合同、天空实体和全部 MaterialX 表现。旧构建视觉及性能标志均为 false。归档 HillCourt.glb SHA-256 为 B26AB2DAFE731EC7FBAFCAF7178933FD59CF90022C9888334BDDAE1BE08CB2B9。默认新件检测拒收该旧件。此次未执行构建、Blender 或 UE，未实测新场景。
