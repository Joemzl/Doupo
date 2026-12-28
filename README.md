# Doupo

UE 5.8 第三人称动作 RPG。当前正在制作第一章第一关「乌坦城」的 1-3 萧家后山修炼。青衣 v01 与 [ART-31「山腰月夜」五图](docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)已确认，正式资产和体验仍需验收。

## 从这里开始

- **领任务**　[岗位与协作约定](AGENTS.md) → [任务清单](docs/project/TASKS.md) → 任务指定的专业资料和技能。日常接单无需通读历史。
- **排期和验收**　[路线与阶段条件](docs/project/ROADMAP.md) · [M1 验收单与 Persistent 启动指令](docs/qa/M1_ACCEPTANCE.md) · [后山玩法及用例](docs/design/GD-06.md) · [美术交接](docs/art/ART_PIPELINE.md) · [资产索引](docs/art/ART_DIRECTION.md)
- **查依据**　[决策](docs/project/DECISIONS.md) · [进度](docs/project/PROGRESS_LOG.md) · [分支规范](docs/project/GIT_BRANCHES.md) · [第一章剧情](docs/narrative/WORLDBUILDING.md)

- **制作场景**　[UE 原生场景工作流](docs/art/ENVIRONMENT_PIPELINE.md) · [场景技能](.agents/skills/ue-environment-production/SKILL.md) · [后山五图和试玩基线](docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)

## 选择工程版本

| 目的 | 入口 |
| --- | --- |
| 第一关与原生后山重制 | 安装 Git LFS，按[客户端交接](docs/engineering/README.md)编译后打开 [Doupo.uproject](Doupo.uproject)。默认地图为 [L_Training](Content/Doupo/Maps/L_Training.umap)。当前默认入口保留旧版。新版按[独立交接](docs/project/TASKS.md#后山原生重制交接)验证，尚未切换。查 [M1 交付入口](Handoff/M1/README.md)与[任务清单](docs/project/TASKS.md) |
| 回看上一轮 | [原型 709ebc1](https://github.com/Joemzl/Doupo/tree/archive/ch01-lv01-wutan-prototype/Handoff/M1) 的 `Handoff/M1/README.md` 提供试玩、录像和复测入口。需试玩时在独立工作树打开原型工程。实机使用本地试制资产，不代表正式美术管线已通过 |

白衣版与旧客户端已退役。往期任务和历史操作见[基线归档](docs/archive/BASELINE.md)。
