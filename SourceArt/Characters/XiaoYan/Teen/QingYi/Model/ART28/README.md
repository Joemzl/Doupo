# ART-28 · 萧炎 · 少年期 · 青衣 · 含发头部小样

2026-12-27，第一章第一关 1-3 萧家后山修炼。角色美术，启动基线 `8c17381`。**头部单次运行已成功，[原件和同光审形证据](Head_v01/README.md)已归档，待主美、TA 复核。以下为提交前记录。** 本阶段交制作人复核。画布保留给角色美术，不在其他树重复建单。本次已核对节点扣费菜单，订阅覆盖仍待确认，未获制作人运行放行。

## 个人额度核查

- 已安装 MagicLomix 1.4.8，PowerShell 7，Python 3.12.10。官方客户端用户面板实见「个人额度」选中，「团队积分」「免费积分」未选。进入「比较可用模型」选「3D」，Tripo H3.5 一行标示个人、团队均可用；同页 Tripo 3D 3.1、P1 显示个人可用，P2、Rigging、Animation、Format 显示个人不可用。没有换模型或切换付款来源。
- 该页说明提交时校验余额。点击「查看用量明细」后未取得可归属于此节点的用量或价格证明。未查凭据。安装包 `artStudioAssetModels.js` 将 H3.5 计价描述为按供应商实测积分。工坊中文资源提供个人积分和团队积分渠道，部分模型有渠道限制。账户的个人额度、工坊个人积分和编程模型个人订阅不可直接等同。未取得当前个人订阅明确包含 H3.5、本次估价、可用订阅余量、是否另扣积分的证据。历史试件结算未知，不能外推。

## 本次画布核价复查

- 在「智能体」编辑器组 1 选中下述唯一画布和模型节点。用清单中的 flow 与 recipe_sha256 作为 Invoke-TripoPanel.ps1 的 -FlowId 和 -RecipeHash 参数，未传提交开关。面板预检通过，Tripo H3.5 多视图 4/4，正、后、左、右端口齐全。
- 展开该节点「扣费渠道」，实见「个人积分」已选、「团队积分」未选，两者均可选，提示「部分模型仅支持团队积分」。无单独的「仅用订阅内额度」选项。固定型号仍可在已验证的服务通道间切换，这一说明没有给出扣费回退规则。
- 本节点没有显示预估积分、订阅余额、抵扣范围或超额处理。可确认当前选择个人积分，无法确认本次仅消耗订阅所含份额。未见团队自动回退、自动充值或额外付费的提示，也未见余额不足时强制停止的保证。不能据此判断会发生或排除上述扣费。
- 已收起菜单、保留画布与节点，前台已释放。未切换渠道、运行或提交。复查后配方摘要与 6a20b24 清单相符，离线预检再次通过。请制作人核定本次 H3.5 含贴图与 PBR 的个人积分来源、可用量和不足时处理规则，确认仅用订阅内额度后另行放行。

## 输入与接线

[青衣 v01](../../Concept/XiaoYan_Teen_QingYi_Concept_v01.png) → 主美 ART-27 `65a8a89` 的 Full、Head 两份母稿 → H01–04。核过两母稿、八张分图摘要及 Head 的 Git LFS 指针。仅复制四张 Head，均为 ImageGen 设计分图，无镜像，未使用联调反推图。全身组只作比例与左右复核。四图 1024² RGB PNG，各约 0.8–0.9 MiB。create-game-assets 像素规格、拼版检查通过，眉眼、眉心发尖、耳后及后颈发层可读，背面下颌为推算线。角色美术认可作为本次首件输入，实际远眼与耳后深度需查候选网格。

| 端口 | 审核稿 | 核对 |
| --- | --- | --- |
| main_view | [H01](Head_v01/Views/main_view.png) | 面朝镜头，斜刘海居中，双瞳可见 |
| back_view | [H02](Head_v01/Views/back_view.png) | 后脑叠束，按全身背面查立领遮挡 |
| left_view | [H03](Head_v01/Views/left_view.png) | 从人物左侧看，鼻尖朝画面左 |
| right_view | [H04](Head_v01/Views/right_view.png) | 从人物右侧看，鼻尖朝画面右 |

按 TA-10 `c9f39c1` 预配准。含发尖全高 174 cm，发尖至下颌约 27.2 cm，约 6.4 头身，眼线 155.9、下颌 146.8、领缘 148.2 cm。Head 发尖、眼线、下颌 y 为 64、637、924 px。保留下颌以下颈段，不把整张图等比套到 174 cm，不改骨长。

[提交前清单](Head_v01/manifest.json) · [脱敏配方](Head_v01/recipe.redacted.json)。独立画布 `Doupo_ART28_XiaoYan_Teen_QingYi_Head_H35_v01`，四个 input.image 的 out 直连 m_head，指定 tripo-3d-3.5。候选参数选 80,000 面上限以便头发轮廓检查，detailed 几何、standard 纹理、原图对齐、PBR 与 UV 开，不开自动拆件。此为预检选择，非实测面数或运行时预算。安装版静态约束为多视图 2–4 张、必有正面、每图最大 8 MiB，本项目要求四路 PNG。三角面，标准几何上限 200 万、精细 500 万，下限 500。PBR 依赖纹理，自动拆件与纹理、PBR 互斥。快速纹理需指定 v3.5-20260815。模型准入以实时界面为准。

本机专属资产库四个独立 ID，入库文件、元数据与清单一致。创建前查主树及工作树同名 pending、新画布历史；预检通过，未见 run、task 或 pending。配方原始字节备份仅在本树 `Saved/ART28/<flow>.before.json`。清单摘要对应实际画布文件，脱敏副本以占位符代替本机资产根，不直接运行。任何参数、图或配方变更须重新核对。

## 离线复验与取回

从本工作树根执行。前两步只读，不打开客户端，`billing=not_checked` 是预检脚本的正常返回。

~~~powershell
$d = 'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28'
$check = '.agents/skills/magiclomix-modeling/scripts/check_tripo.py'
$manifest = "$d/Head_v01/manifest.json"
python -I -B -X utf8 "$d/recover.py" $manifest
if ($LASTEXITCODE) { throw 'PNG 核查失败' }
python -I -B -X utf8 $check $manifest --preflight
if ($LASTEXITCODE) { throw '须核对输入、配方及历史' }
~~~

[recover.py](recover.py) 复用项目通用校验。仅在另行批准且本次作业已成功时，按实际 UUID 执行下列取回，拒收 consumer 派生版、缺失关联和目标重名。脚本不提交作业。若会话中断先查原作业，不重投。

~~~powershell
python -I -B -X utf8 $check $manifest --run $runId
if ($LASTEXITCODE) { throw '核对原作业和回执' }
python -I -B -X utf8 "$d/recover.py" $manifest --run $runId --out "$d/Head_v01/Received"
if ($LASTEXITCODE) { throw '核对关联、原件及目录' }
python -I -B -X utf8 $check "$d/Head_v01/Received/manifest.json" --local
~~~

本阶段用 ART-22 历史回执只读回归，四路执行计划、request_id 和 job_id 配对通过，original.glb 与仓库旧件摘要一致。单独复制到本树 Saved/ART28 的诊断批次通过 --local 与 --run，解析到一个网格、一个材质、77,738 三角面、三张内嵌 4096² 图。旧件 reused=true、settlement=unknown，未用于本次模型。原检查器 9 个测试通过，另验证缺口、左右文件调换、路径重复、摘要错误、错误运行号、归档目录重用、已有作业再预检均拒绝。

**后续** 取得新运行回执后保留运行 ID、原始回执摘要、请求及任务关联、复用、结算、原始 GLB 摘要。原始回执只在工坊保留，提交脱敏记录。角色美术 Blender 空场读回、尺度及发层检查，交主美审形、TA-10 评估试绑，再记录精修和实际采用部件。本次无新增推理、原始模型、采用结论或实机结果。
