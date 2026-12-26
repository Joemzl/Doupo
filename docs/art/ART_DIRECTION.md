# 美术方向与资产索引

所有章节先看[美术制作与交接规范](ART_PIPELINE.md)。新增角色造型、道具或场景版本时，在下表登记专业文档入口，按[交接模板](ART_PIPELINE.md#交接模板)保留概念评审与实机验证记录。操作脚本见[建模工具与交接](#建模工具与交接)。

[美术参考库与第一关索引](../../SourceArt/References/README.md) · [漫画原件投放目录](../../SourceArt/References/Manga/)

[ART-15 人物画风与造型稿](ART-15.md) · 萧炎按用户决定采用漫画后期画风。萧宁、云山等可取前期画风。衣装按剧情时期分别核对。

[青衣萧炎](ART-17.md)已接入[后山试玩](../../Handoff/M1/README.md)，由用户验收最终体验。[白衣版](CHARACTERS/XIAOYAN.md)已废弃，仅供复盘。近景优先看五官和头发，越肩战斗视角优先看剪影、掌心、目标和动作辨识度。

| 对象 | 当前资料或设计需求 | 关联任务 |
| --- | --- | --- |
| 萧炎 · 少年期 · 青衣 | 第一章第 1 关后山修炼。[概念稿 v01](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) 已确认 · [四视图](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART25/XiaoYan_Teen_QingYi_Ortho_v01.png) · [MagicLomix 四路输入预检](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART25/Workflow/README.md) · [网格与绑定](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/README.md) · [动作](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/README.md) | ART-17、ART-25、ART-26、TA-09、ANIM-02 |
| 萧炎 · 少年期 · 青衣配件 | [黑色古戒试件](ART-22.md)用于验证自动化，需简化并修正拓扑，未正式接入 | ART-22 |
| 萧家后山 · 修炼场 · 月夜 | [C「月下独练」v01 已确认](ENVIRONMENTS/XIAO_FAMILY_HILL.md) · [主美机位与木靶结构](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/ART25/README.md) · [后山地图与材质](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/README.md) · [AGE Genesis 尺度核验](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/Workflow/README.md) | ART-24、ART-25、ENV-01、ENV-02 |
| 后山斗技与界面 | [特效接入](../../Handoff/VFX02/R2/README.md) · [掌心气流](../../Handoff/VFX02/R7/README.md) · [斗技图集与 HUD](../../SourceArt/UI/Training/README.md) · [动作音效](../../SourceArt/Audio/HillCourt/README.md) | VFX-02、PM-14、PM-15 |
| 负尺少年 | 评估头部、内搭、腰饰和靴子的复用。历练装、背带、玄重尺需兼顾越肩视野 | ART-03、TA-03 |
| 紫晶翼狮王 | 区分常态与狂化，头部与双翼应帮助玩家判断攻击方向。参照 [Boss 规格](../design/BOSS/AMETHYST_LION.md) | ART-04 |
| 魔兽山脉 | [祭坛、山道与平台的场景需求](ENVIRONMENTS/MOUNTAIN_TRIAL.md) | ART-05 |
| 开篇角色与道具 | 药老与古戒、纳兰嫣然等的出场和造型需求，参照 [章节规划](../narrative/WORLDBUILDING.md) | ART-06 |

## 重要角色的时期与服装

重要角色从概念稿到实机交付，统一标注 **角色 · 剧情时期 · 服装**。主美在任务中写明适用章节、关卡或剧情段落。角色美术、TA、动作和客户端在工坊画布、文件、交接与验收时沿用同一名称。

| 角色 · 时期 · 服装 | 适用剧情 | 当前依据 |
| --- | --- | --- |
| 萧炎 · 少年期 · 青衣 | 第一章第 1 关「萧家后山修炼」 | `XiaoYan/Teen/QingYi/`。采用漫画后期画风，剧情年龄仍为少年 |
| 萧薰儿 · 少年期 · 服装待定 | 具体出场段落待定 | [早期青白衣](ART-15.md)仅作参考。服装定名后再建立正式目录 |

- **目录与命名**　`SourceArt/Characters/` 和 `Content/Doupo/Characters/` 下都按 `<角色>/<时期>/<服装>/<类别>/` 组织。文件名保留前三项，单独导出也能辨认。例如源稿 `XiaoYan_Teen_QingYi_Concept_v01.png`、UE 骨骼网格 `SK_XiaoYan_Teen_QingYi`。任务号、地名和版本号不能代替时期或服装。
- **成长与换装**　同一时期换装，在该时期下新增服装目录。进入新时期，即使沿用旧衣也另建时期目录，注明沿用哪些部件。同一造型修订才递增版本号。跨关沿用同一套资产时补充适用剧情，保留一份源文件。
- **共享与验收**　共用的头部、骨架或动作保留单一来源，各套造型记录引用路径、版本和验证结果。交接时核对任务标注、路径、文件名和实际造型。缺时期、服装或适用剧情时标为待确认，补齐后再正式交付。

## 建模工具与交接

2026-12-26 用户确定 ART-14 工具分工。萧炎的资产选择以后续 ART-17 决定为准。[AGE 角色试件](ART-13.md)只供比例参考。

### 角色美术 · MagicLomix

主美给出造型与四视图基准。角色美术使用 MagicLomix 美术工坊，已验证的样例为 Tripo H3.5。新建独立画布，四个图片输入直连一个模型生成节点，按正、后、左、右核对图片。画布位置为 `%USERPROFILE%/.magiclomix/studio/artstudio/workflows/<FlowId>/`。打开目标画布，在编辑器组 1 选中模型节点并显示配置面板和底部扣费渠道。

- [工坊预检脚本](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1) 通过 Windows UI Automation 连接本机中文工坊 1.4.8。PowerShell 7 在仓库根目录运行下方命令可复核腰封样例。新画布使用独立 Doupo_ 名称，传入 `-FlowId` 与人工核对的配方 SHA-256 `-RecipeHash`。默认只检查，执行期间保持窗口与画布不变。
- [回执脚本](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Check-SashRun.ps1) 仅适用于 ART-10、ART-12 腰封。其他资产按新运行 ID 核对计划模型、四路源图、云端状态、复用标记、GLB 哈希与几何，另核用量明细。
- [ART-22 古戒](ART-22.md) 已验证自动打开画布、选中节点、预检个人积分、`-SubmitOnce` 单次点击、等待云端、取回 GLB 与 Blender 读回。由多步操作完成。结算仍未知，未验证无人值守批量执行。此次授权仅限古戒一笔，通知本身不授权提交、扣费或重试。

```powershell
& './SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1'
& './SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Check-SashRun.ps1' -FlowId Doupo_ART12_Sash_H35
```

角色美术在 Blender 复核比例、轮廓、拓扑、UV 和烘焙，交可编辑源文件及贴图。TA 核对骨架、绑定与导入，动作设计只使用 TA 发布的绑定副本。

### 场景美术 · AGE Studio + Genesis

建场景前查[场景概念图](ART_PIPELINE.md#场景概念图)与确认范围。允许灰盒先验证空间。正式布景、材质和灯光应有对应的视觉基准，并在相同机位复核。

按 [ART-10](ART-10.md) 在独立工作目录核对本机 OAuth 提供商与连接。使用 [后山工作流定义](../../SourceArt/Environments/XiaoFamily/ART10/AGE.workflow.json) 作参考，检查绝对路径。已验证修订 2 的 Agent 节点经内置 Genesis MCP 建场景。以下命令用于检查连接与工作流，不发起场景生成。

```powershell
sparkn provider list
sparkn tasks connect
sparkn workflow get doupo-art10-genesis-probe --revision 2 --schema
sparkn workflow compile doupo-art10-genesis-probe --revision 2
```

新任务另取场景名与请求 ID，保留 Genesis 源场景、构建和 portable 导出。检查实际场景与导出物，在 Blender 读回尺寸、朝向和地面高度，按 [ENV-01](../../Handoff/ENV01/README.md) 在独立 UE 地图核对镜头、遮挡和尺度。主美审核视觉，TA 复核材质与导入，客户端负责玩法地图、碰撞和最终集成。场地尺寸与玩法变化先与主策划核对。

## 交付位置

角色说明放在 `CHARACTERS/`，环境说明放在 `ENVIRONMENTS/`。每份说明标明适用时期、可复用部件、源文件、预览效果和待确认项。模型、图像与导出文件进入 [SourceArt](../../SourceArt/)，UE 资产进入 [Content/Doupo](../../Content/Doupo/)。进度更新到 [任务清单](../project/TASKS.md)。
