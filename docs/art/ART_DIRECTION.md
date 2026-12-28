# 美术方向与资产索引

所有章节先看[美术制作与交接规范](ART_PIPELINE.md)。新增角色造型、道具或场景版本时，在下表登记专业文档入口，按[交接模板](ART_PIPELINE.md#交接模板)保留概念评审与实机验证记录。工具入口见[建模工具与交接](#建模工具与交接)。

[美术参考库与第一关索引](../../SourceArt/References/README.md) · [漫画原件投放目录](../../SourceArt/References/Manga/)

[ART-15 人物画风与造型稿](ART-15.md) · 萧炎按用户决定采用漫画后期画风。萧宁、云山等可取前期画风。衣装按剧情时期分别核对。

[青衣萧炎制作方案](ART-17.md) 待制作人通知启动。[白衣版](CHARACTERS/XIAOYAN.md)已废弃，仅供复盘。近景优先看五官和头发，越肩战斗视角优先看剪影、掌心、目标和动作辨识度。

| 对象 | 当前资料或设计需求 | 关联任务 |
| --- | --- | --- |
| 萧炎 · 少年期 · 青衣 | 第一章第 1 关后山修炼。[概念稿 v01](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) 整体造型已确认，四视图与三维待验 | ART-15、ART-17 |
| 萧炎 · 少年期 · 青衣配件 | [黑色古戒试件](ART-22.md)用于验证自动化，需简化并修正拓扑，未正式接入 | ART-22 |
| 萧家后山 · 修炼场 · 月夜 | [C「月下独练」v01 已确认](ENVIRONMENTS/XIAO_FAMILY_HILL.md)。出生与近身机位、实机表现待验 | ART-15、ART-10、ENV-01、ART-24 |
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

按 ART-14 分工，从[制作规范](ART_PIPELINE.md#从需求到实机)进入对应技能。操作步骤与检查脚本由技能维护。

| 岗位 | 操作入口 | 已验证范围 |
| --- | --- | --- |
| 角色美术 | [MagicLomix 四视图建模](../../.agents/skills/magiclomix-modeling/SKILL.md) | [ART-22 古戒](ART-22.md)单件提交与取回，结算未知。整角待验。[AGE 角色试件](ART-13.md)仅供比例参考 |
| 角色美术、TA、主美 | [Blender 角色局部精修](../../.agents/skills/blender-character-refinement/SKILL.md) | [ART-30 案例](../../.agents/skills/blender-character-refinement/examples/ART30.md)已用青衣原头验证静态查件、几何与 UV 差异、五向同光和后发复查。局部参数仅适用于本例 |
| 场景美术 | [AGE Studio 与 Genesis](../../.agents/skills/age-genesis/SKILL.md) | [ART-10 后山灰盒](ART-10.md)与 [ENV-01 导入验证](../../Handoff/ENV01/README.md)。月夜成景待验 |

## 交付位置

按[文件与交付](ART_PIPELINE.md#文件与交付)归档[源文件](../../SourceArt/)和 UE 资产（`Content/Doupo/`），在[任务清单](../project/TASKS.md)更新交接状态。
