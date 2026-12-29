# 美术方向与资产索引

所有章节先看[美术制作与交接规范](ART_PIPELINE.md)。新增角色造型、道具或场景版本时，在下表登记专业文档入口，按[交接模板](ART_PIPELINE.md#交接模板)保留概念评审与实机验证记录。工具入口见[建模工具与交接](#建模工具与交接)。

[美术参考库与第一关索引](../../SourceArt/References/README.md) · [漫画原件投放目录](../../SourceArt/References/Manga/)

[ART-15 人物画风与造型稿](ART-15.md) · 萧炎按用户决定采用漫画后期画风。萧宁、云山等可取前期画风。衣装按剧情时期分别核对。

[青衣萧炎制作方案](ART-17.md)已启动，当前阶段查[任务清单](../project/TASKS.md)。[白衣版](CHARACTERS/XIAOYAN.md)已废弃，仅供复盘。近景优先看五官和头发，越肩战斗视角优先看剪影、掌心、目标和动作辨识度。

| 对象 | 当前资料或设计需求 | 关联任务 |
| --- | --- | --- |
| 萧炎 · 少年期 · 青衣 | 第一章第 1 关后山修炼。[概念稿 v01](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) 已确认。[四视图](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/README.md) · [全身原件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/README.md) · [ART-30 全身原头精修](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART30/XiaoYan_Teen_QingYi_ART30.blend) · [五向同光对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART30/XiaoYan_Teen_QingYi_ART30.png)。用户于 2026-12-28 确认 Blender 静态面部精修版 `7b22624`。UE 仍用旧版 [74 包](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.sha256) `fb9c708`，旧版装配和复审见 [M1 交付入口](../../Handoff/M1/README.md) | ART-15、ART-17、ART-27 至 ART-30 |
| 萧炎 · 少年期 · 青衣配件 | [ART-22 单件](ART-22.md)只作历史验证。本次[戒环、绳根与领口](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Zone02/README.md)随青衣复验 | ART-22、ART-29、TA-10 |
| 萧家后山 · 修炼场 · 月夜 | [ART-31 五图、装配顺序与玩家验收](ENVIRONMENTS/XIAO_FAMILY_HILL.md)。Veil 为本地独立试玩基线，后续候选按[任务清单](../project/TASKS.md)分开复核 | ENV-05、RTA-01、CL-14、ART-33 |
| 负尺少年 | 评估头部、内搭、腰饰和靴子的复用。历练装、背带、玄重尺需兼顾越肩视野 | ART-03、TA-03 |
| 紫晶翼狮王 | 区分常态与狂化，头部与双翼应帮助玩家判断攻击方向。参照 [Boss 规格](../design/BOSS/AMETHYST_LION.md) | ART-04 |
| 魔兽山脉 | [祭坛、山道与平台的场景需求](ENVIRONMENTS/MOUNTAIN_TRIAL.md) | ART-05 |
| 开篇角色与道具 | 药老与古戒、纳兰嫣然等的出场和造型需求，参照 [章节规划](../narrative/WORLDBUILDING.md) | ART-06 |
| 斗技卷轴、药瓶和丹药 | 四阶卷轴、双瓶及朱红丹药的三维初样已通过主美审形。独立分支 `a9c3e70` 的 `Handoff/PROP01/README.md` 含卷轴提案、横排原帧、尺寸及源件入口。实机待验 | [ART-41 / PROP-01](../project/TASKS.md#当前工作) |
| 游戏启动主界面 | 用户已确认「乌坦夜色」为前期视觉基准。独立分支 `feat/ch01-lv01/art-42-title-concept` 的 `8ecb21e`，本地 `Saved/W/ART-42/SourceArt/UI/ART42/Title-01.png`。保留青衣背影、乌坦城夜景、书法题字与四项纵排菜单。后续可随关卡迭代 | [ART-42、UX-02](../project/TASKS.md#当前工作) |
| 战斗 HUD 与双层地图 | HUD 第二稿 `eebacb0`、双层地图 `526c996` 与交互图 `0cce5db`。本地横排入口 `Saved/Handoff/ART43-44/index.html`，可打开地图往返演示。按[战斗界面与教学调整](../project/DECISIONS.md)复审，未实装 | [ART-43、ART-44](../project/TASKS.md#当前工作) |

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
| 角色美术 | [MagicLomix 四视图建模](../../.agents/skills/magiclomix-modeling/SKILL.md) | [ART-22 古戒](ART-22.md)为历史单件。本轮头部和全身四图各提交一次，原件可读，两份回执均标记复用，结算未知。[AGE 角色试件](ART-13.md)仅供比例参考 |
| 角色美术、TA、主美 | [Blender 角色局部精修](../../.agents/skills/blender-character-refinement/SKILL.md) | [ART-30 案例](../../.agents/skills/blender-character-refinement/examples/ART30.md)已用青衣原头验证静态查件、几何与 UV 差异、五向同光和后发复查。局部参数仅适用于本例 |
| 场景美术 | 全项目用 UE 独立地图、可追溯的素材库及 Blender 定制源件 | [场景工作流](ENVIRONMENT_PIPELINE.md) · [场景技能](../../.agents/skills/ue-environment-production/SKILL.md) · [后山验收](../qa/M1_ACCEPTANCE.md) |

## 交付位置

按[文件与交付](ART_PIPELINE.md#文件与交付)归档[源文件](../../SourceArt/)和 UE 资产（`Content/Doupo/`），在[任务清单](../project/TASKS.md)更新交接状态。
