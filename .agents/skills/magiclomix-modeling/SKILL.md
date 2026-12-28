---
name: magiclomix-modeling
description: 用于 Doupo 角色或配件的 MagicLomix 工坊 Tripo H3.5 四视图建模，检查画布与授权、核对运行回执、取回候选网格并交 Blender 精修。也用于只读复核历史交付。
---

# MagicLomix 四视图建模

从仓库根目录运行命令。主美确认输入，角色美术负责生成与精修。技术检查通过只代表本步骤合格。按[美术规范](../../../docs/art/ART_PIPELINE.md)和当前任务另验造型、动作与实机。在 PowerShell 7 中将 `$check` 设为 `.agents/skills/magiclomix-modeling/scripts/check_tripo.py`，`$manifest` 指向本次清单。仅查旧件时直接走「核对运行与归档」，不要新建或运行画布。

## 准备新资产

1. 核对角色、时期、服装或道具、部件、版本及获准使用的素材。主美交同姿、同高、同脚底线的独立正交图。检查人物左右和非对称标记。斜视、拼版、从联调模型反推的四图只能辅助审形。缺图回主美。青衣先看[头脸、发束与衣装风险](../../../docs/art/ART-17.md)，不得复用废弃白衣。
2. 在工坊中新建独立 `Doupo_` 画布。四张 PNG 分别入库，用四个 `input.image` 的 `out` 直连同一 `gen3d.image_to_high` 的 `main_view` 正、`back_view` 背、`left_view` 人物左、`right_view` 人物右。按端口接线，校对节点、面数、纹理、PBR、UV。勿将历史编辑请求当成可运行的画布。
3. 在资产目录写本版清单。参照[古戒清单结构](../../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/manifest.json)，填自己的 `asset`、来源、版本、`flow`、`node`、`model`（`tripo-3d-3.5`）和 `views`。每个端口填清单同目录下的相对 `file`、工坊资产库相对 `asset`（`imported/…`）和源图 `sha256`。核对配方后存提交前副本并登记 `recipe_sha256`，新清单不填 `output`。变更输入或配方须重新核对。

## 提交前实查

使用 Python 3.11+。工坊默认根为 `$HOME/.magiclomix/studio/artstudio`，画布为 `workflows/<flow>/<flow>.artflow.json`。[检查脚本](scripts/check_tripo.py)只读。预检要求画布的 `asset_root` 与所选工坊的 `assets` 绝对目录一致，使用 `--studio` 指定离线副本时也一样。四张图片内容全部相同时退回检查，允许对称视角相同。

```powershell
python -I -B -X utf8 $check $manifest --preflight
if ($LASTEXITCODE) { throw '检查清单、画布、四路图片和历史任务' }
$spec = Get-Content -LiteralPath $manifest -Raw -Encoding UTF8 | ConvertFrom-Json
$panel = './SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1'
& $panel -FlowId $spec.flow -RecipeHash $spec.recipe_sha256
```

- 运行最后一行前，用 `MagicLomix.exe --reuse-window <新画布绝对路径>` 打开编辑器，选「在智能体窗口中打开」。在工坊首页打开同名画布，核对编辑器组 1 标签，选中模型生成节点并露出底部运行和扣费控件。原[面板脚本](../../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1)适配本机中文 1.4.8，固定安装路径，默认参数指旧腰封。务必显式传入两项参数。预检只展开和收起菜单，不发起作业。控件或版本不符先排查。
- 核实实际工作区、个人积分渠道、节点适用额度、预计消耗和任务授权。个人积分选中不证明订阅覆盖。已授权且在范围内可以消耗相应额度。仍不明确时记录所见与缺口，只暂停这次提交并报制作人，继续整理输入和做离线检查。不得自行切换团队、充值或换工具。
- 获准生成才在同一工作树保持选中状态，重新核对四路，给上面最后一行追加 `-SubmitOnce` 执行一次。保留 `Saved/ART12/<flow>.pending`。30 秒内未返回、确认框、已有历史、回执不明时，先查原画布和作业，不再点击或换画布重投。跨工作树也核对既有记录。

## 核对运行与归档

仅查旧件可在仓库根目录单独运行下例。`--local` 只验清单所列四图和已归档 GLB，无需工坊、联网或读取运行回执。

```powershell
python -I -B -X utf8 .agents/skills/magiclomix-modeling/scripts/check_tripo.py SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/manifest.json --local
```

- 将 `$runId` 设为本次实际 UUID，运行 `python -I -B -X utf8 $check $manifest --run $runId`。核对提交时的 plan、画布、节点、模型、四路入库路径与源图摘要，以及云端和本地状态。检查失败时查 `workflows/<flow>/runs/<runId>.json`，勿按当前下拉框、最新文件或预览推断。保留原始回执，脱敏后交接。老版 `Check-SashRun.ps1` 只认腰封，`ART22/collect.py` 只认古戒。
- 核对同一节点的 `request_id`、`job_id`。本地与云端标识冲突则拒收。缺失时 `job_link=unverified`，见 `unverified_ids`。这时只可归档候选，云端关联未核实，结算记为未知。即使标识一致也另查用量。
- 成功后按输出 `glb` 从工坊 `assets/` 取回单文件 GLB，另存本版，若目标同名文件内容不同则停写。记录 `output.run_id`、`file`、`sha256`、`receipt_sha256`、`reused`、实际用量或 `settlement` 未知。复用不代表新推理。用 `python -I -B -X utf8 $check $manifest --local` 离线复核四张源图与已归档 GLB。只读检查可重复。确需再生成时，核实上次终态、本次授权与剩余额度后使用新画布和新清单。
- 在空 Blender 场景读回，检查尺度、朝向、网格、材质和贴图。保留原件，记录沿用与重做的部件。角色出现发肤混色、折痕或五官模糊时，交[Blender 角色局部精修](../blender-character-refinement/SKILL.md)定位原因并同光复核。全身试绑与代表动作通过后定拓扑、UV、烘焙，交 TA。仅[古戒单件测试](../../../docs/art/ART-22.md)实测过工坊自动点击，整角质量与批量运行须另验。
