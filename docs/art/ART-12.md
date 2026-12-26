# ART-12 · MagicLomix H3.5 订阅验证

> **后续验证**　[ART-22 古戒](ART-22.md) 已实际完成一笔自动提交及模型归档，个人积分实际扣量仍待结算证据。下文为腰封测试时的记录。

2026-12-26 · 主美 · 测试基准为 [ART-10 四视图](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/)，MagicLomix 1.4.8。目标为仅用现有 OpenAI 订阅完成四视图建模，不新增 Tripo 订阅或动用其他积分。

## 画布与执行记录

| 核查项 | 本机结果 |
| --- | --- |
| 画布 | `%USERPROFILE%/.magiclomix/studio/artstudio/workflows/Doupo_ART10_Sash/Doupo_ART10_Sash.artflow.json` |
| 当前模型 | `m_sash` 为 `gen3d.image_to_high`，模型 ID 为 `tripo-3d-3.5`，上限 80,000 面，启用纹理、PBR 和 UV |
| 输入 | 四路 input.image 直连 main_view、back_view、left_view、right_view。源 PNG、入库文件、画布哈希四路一致 |
| 既有运行 | `b4ef5578-229a-4c5a-a6cf-b301ba6991df` 的 plan 指向 `sanqian:tripo-3d-h3.1`，四路输入一致，成功回执的 GLB 哈希匹配，78,780 面。该输出标有 reused，结算状态为 unknown |
| 计费界面 | 用户截图为 Tripo H3.5、多视图 4/4、超清。用户确认下拉框仅有个人积分和团队积分，当前选中个人积分。未显示本次价格或结算来源 |

**验收时按运行 ID 查对应 plan，不能把当前下拉框的型号套用到历史预览上。** 原 H3.1 的 280 积分为历史报价，无法用于 H3.5。账户两次余额相差 961，也无法仅凭差额归因到一次任务。

### 账户与聊天证据

用户另附的账户界面勾选“个人额度”，团队积分为 0，免费积分为 2,508 且未选中。聊天选择器显示“OpenAI · 个人订阅”，模型 GPT-6.3-Astra。这支持个人额度可选择订阅对话模型。尚未看到将 Tripo H3.5 的 3D 作业计入该订阅的合同、实时明细或实际回执。即使免费积分不变，也要排除个人积分另扣、缓存复用或延迟结算。

### 复查

已执行 [只读检查脚本](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Check-SashRun.ps1)，可从仓库根目录使用 PowerShell 7 复跑。脚本只读取该画布及对应本地文件，不提交任务。Views 是执行计划中与项目源图哈希相符的输入端口数量，FileOK 表示本地 GLB 与该次回执哈希一致。费用字段只能说明回执中记录的状态。若平台更换文件布局，需先核对脚本与实际路径。

```powershell
& './SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Check-SashRun.ps1'
```

本次桌面控制工具受 Windows 登录错误 1385 阻断。`magicstudio agent --help` 缺少 magiclomix-tunnel.exe，`magicstudio chat --mode agent --reuse-window` 的只读请求退出码为 0，但核查时没有收到工坊报价回执，也未检出 H3.5 作业。未修改画布或账号，未发起建模。仅靠 CLI 启动结果不能判为自动化通过。

## 自动化条件

1. 先核实 H3.5 节点报价和实际额度来源。OpenAI 对话可用、个人积分已选、运行按钮能点击，都不能单独证明 3D 作业由订阅覆盖。
2. 如明确可走订阅且不额外扣费，使用同一组四张图，只测一次 m_sash。记录提交前后各渠道余额、用量明细及新任务 ID。禁止自动回退、重试或重复提交。
3. 用运行计划核对实际模型、输入、作业状态、是否复用与产物。若命中历史缓存，只验证了取回结果。若结算未知，需结合该笔用量明细确认。单次成功也不能证明无限量。
4. 任一项未确认时，暂停自动提交 3D 任务。原画、四视图、已生成模型整理和独立场景工作可继续。

## 独立画布试验

已在 MagicLomix 的本机工作流目录新建单独的 v3 配方文件 `workflows/Doupo_ART12_Sash_H35/Doupo_ART12_Sash_H35.artflow.json`，SHA-256 为 `B1F5FC24D9FB01A608A35974B17C1A3A89F6F86347277AB953A2972BF0C92D2A`。采用文件方式创建，未写工坊索引。用户在工坊确认新画布已显示，可区分新旧工作流。原画布哈希复查未变。新画布仅引用已入库四张图，采用当前 H3.5 参数，不含 H3.1 备用草稿、历史作业、生成图片节点或计费凭证。

通过 `magicstudio chat --reuse-window --mode agent --add-file` 附上新画布，请工坊用自身 SDK 检查后只尝试一次 m_sash，限制为 OpenAI 订阅覆盖，不额外扣费。命令退出码 0 只能证明启动命令已返回。旧画布的结果不计入此次试验。

[只读脚本](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Check-SashRun.ps1) 现可按画布分别验证。使用 PowerShell 7 运行下列命令，不传 FlowId 则继续查旧画布。

```powershell
& './SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Check-SashRun.ps1' -FlowId Doupo_ART12_Sash_H35
```

## 2026-12-26 · 用户手动运行后的复核

独立画布运行 `5d930295-6a8a-42c9-9ee5-29042845dbc4` 的计划为 `tripo-3d-3.5`，四个输入哈希与源图相符。m_sash 及云作业均为 succeeded。工坊菜单实测选中个人积分。回执含 `reused=true`，云端记录含 `observed_original_request=true`，结算仍为 unknown。尚无法据此认定新推理费用、实际扣分或 OpenAI 订阅覆盖。

模型位于工坊资产目录下的 `ai-generated/f8b8dbef840736e27d3f311f1205a0c2a9eba38c650564b91f0fe686c72ab596/original.glb`。SHA-256 与回执一致，解析得 78,916 个三角面、1 个网格、1 个材质和 3 张图。旧脚本仅接受 consumer.glb，已兼容 original.glb，H3.1、H3.5 均复测通过。

### Windows 工坊预检与下一次验证

本机 Codex 桌面工具启动时报 Windows 1385。经授权的 PowerShell 7 可使用 Windows UI Automation。[Invoke-TripoPanel.ps1](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1) 适配本机 1.4.8 中文界面。保持桌面解锁，在“智能体”窗口编辑器组 1 打开目标画布，选中唯一的模型生成节点，显示配置面板及底部扣费渠道和运行按钮。运行期间不要切换窗口或编辑画布。

```powershell
& './SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1'
```

默认仅预检。已在 ART-12 实测展开并收起菜单、读取个人积分选中状态、确认 H3.5 多视图 4/4 及面板运行按钮支持 Invoke。画布节点另有同名按钮，脚本只取扣费控件所在面板底部的按钮。回执读取用已有成功记录单独验证。

下一次使用新的 Doupo_ 画布，每个画布仅一笔，传入 -FlowId 与已核对的配方 SHA-256（-RecipeHash）。限四个直连图片输入和一个 H3.5 节点，先核对实际图片和费用。仅在该笔个人积分消费获准后追加 -SubmitOnce。脚本拒绝已有运行或任务记录的画布，先在 Saved/ART12 写入独占标记，再调用一次 Invoke，最多等 30 秒查找本地运行计划。遇到确认弹窗、超时或异常时保留标记，人工核实历史与账单，禁止盲重试。新计划只证明工坊已记录任务，须另验云端完成状态和产物。尚未实测付费提交、自动打开画布或无人值守批量执行。
