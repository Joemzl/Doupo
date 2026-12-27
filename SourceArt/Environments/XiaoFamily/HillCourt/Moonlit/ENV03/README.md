# ENV-03 · 萧家后山 / 修炼场 / 月夜

第一章第一关 1-3，阶段一预检，工作树基准 8c17381。**HOLD，未安装、未编译、未送图、未运行。** [月下独练 C v01](../../StyleStudy/Concept/HillCourt_C_v01.png) 确认视觉方向。主美以漫画 P226、228 为练功与弯月依据，山下灯火为设计补充。C 缺标定机位。等 ART-27 的 A/B、布局和木靶拆件审核，制作人核实订阅覆盖及原生写入位置并放行。未复用 709ebc1 的地图、角色或场景。旧灰盒只作文件链路反例。

## 本机实测 · 2026-12-27 北京时间约 21:19

| 来源 | 实测 | 边界 |
| --- | --- | --- |
| AGEStudio.exe 文件版本、Sparkn 帮助 | 均 3.10.11，现有 Edge 可响应 | 未启动新服务、登录、改连接或调用 UE |
| SparkRuntime/runtime/feature-plugins/age-genesis | lazy-tools.json 列 66 项，包括 project_create、project_open、modelling_validate、modelling_run_graph、write_mtlx_material、build_scene、inspect_scene_batch、export_scene、export_scene_model，后者有 portable / age 两种 profile | runtime.json 包装清单 0.1.0，随附 genesis/server.zip 内 AGE Genesis (lite) 清单 0.1.14。ART-10 文档记录的 0.2.10 及旧导出 SDK 0.2.4 均不能证明当前会话运行版。feature list --all 无 Genesis 单项，待会话实际发现工具 |
| sparkn provider list | openai-codex，type=openai_chatgpt，9 模型，source=oauth。当前默认 gpt-6.3-astra | 认证路径可见，未显示个人或团队结算归属。未改默认值 |
| sparkn tasks connect 指定本目录及 openai-codex/gpt-6.2-astra | gateway、runtime、project、model 均 ready。model_call 为 unverified，code 为 model_call_not_probed | 仅检查绑定和本地认证前置，不产生付费探测；当前会话推荐状态、服务端模型权与实际扣量未核实 |
| Codex 官方客户端用量查询 | 本机登录的 ChatGPT 账户返回计划标识 prolite，codex 7 天窗口已用 8%，余 92%，ordinaryUsageAllowed 为真；第二窗口未返回 | 此为账户共享快照。无法从 AGE 返回字段确认同一计费账户、该模型和 Genesis 是否共用此窗口。CLI 未显示本工作流额度、单价或附加用量。实际归属、成本及剩余额度均未知 |

21:16 授权仅覆盖审核后的场景设计和布局给 AGE Studio / Genesis 及其个人订阅模型。不得带仓库、漫画原件或账号资料。不得用付费试跑验证归属。由制作人核对 AGE 侧对应个人订阅工作区、模型可用性、工作流和插件是否另计、用量窗口和余额。没有明确覆盖则继续暂停。禁止团队积分、充值、购买素材、额外生成或更换渠道。

## 交接和放行后步骤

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
