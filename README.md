# Doupo

《斗破苍穹》UE 5.8 第三人称动作 RPG。首个综合可玩样板为第一章第 1 关「乌坦城 · 萧家后山修炼」。

**[项目任务清单](docs/project/TASKS.md)** 记录每项工作的负责人、状态、完成条件和交付依据。新对话从 [协作约定](AGENTS.md) 和对应专业入口接手。

## 试玩后山修炼

在 `level/ch01-lv01-wutan` 打开 [Doupo.uproject](Doupo.uproject)。UE 5.8.4 默认进入 `/Game/Doupo/Maps/L_Training`，编辑状态预览月夜环境。按 **Alt + P** 在当前视口运行，青衣少年与木桩随试玩生成。若键鼠没有响应，先单击视口。

**Tab 锁定 → W 走到木桩前、松手 → 左键命中后再点，共三拳 → S + 空格后撤 → 1 吸掌 → 木桩到身前立即按 2。** H 切换自由练习，F5 重置当前模式，Esc 结束试玩。见[操作指南](Handoff/M1/README.md)、[本地分段回看](Handoff/M1/index.html)和[验证记录](Handoff/M1/Verification.md)。

- 初次配置请安装 Git LFS，确认当前提交的二进制文件齐全。本轮仅在本机交付。使用 UE 5.8.4 和 VS 2022 C++ 工具链，在仓库根目录执行 `./Tools/M1/Training.ps1 -Mode Tests -Build` 编译并回归。引擎路径可用 `-Engine` 指定到 `Engine` 文件夹。见[客户端交接](docs/engineering/README.md)。
- [青衣 v01 确认稿](docs/art/ART-17.md)和[「月下独练」C 稿](docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)用于实机试制。[白衣版](docs/art/ART-18.md)和旧关卡已清理。
- `SourceArt/Characters/` 存放原画、Blender 工程、烘焙图和导出文件。`Content/Doupo/Characters/` 存放 UE 资产。重要角色统一按[角色、时期、服装](docs/art/ART_DIRECTION.md#重要角色的时期与服装)分目录，例如[萧炎 · 少年期 · 青衣](SourceArt/Characters/XiaoYan/Teen/QingYi/)。

## 项目与进度

| 想了解什么 | 查看 |
| --- | --- |
| 本轮要做什么，谁在做 | [任务清单](docs/project/TASKS.md) |
| 如何建分支、提交和合并 | [Git 分支规范](docs/project/GIT_BRANCHES.md) · 第一关 `level/ch01-lv01-wutan` |
| 开发顺序与交付条件 | [开发路线](docs/project/ROADMAP.md) · [里程碑](docs/project/MILESTONES.md) |
| 已经做过什么，哪些结论已确认 | [进度记录](docs/project/PROGRESS_LOG.md) · [决策记录](docs/project/DECISIONS.md) |

## 专业文档

| 方向 | 入口 |
| --- | --- |
| 主策划 | [后山教学](docs/design/GD-06.md) · [战斗设计与键位](docs/design/COMBAT.md) · [技能](docs/design/SKILLS.md) · [成长](docs/design/CHARACTER_GROWTH.md) |
| 关卡与 Boss | [魔兽山脉试炼](docs/design/LEVELS/MOUNTAIN_TRIAL.md) · [紫晶翼狮王](docs/design/BOSS/AMETHYST_LION.md) |
| 数值与手感 | [战斗数值](data/combat_params.json) · [手感基线](docs/design/COMBAT_FEEL.md) |
| 美术 | [制作规范与交接模板](docs/art/ART_PIPELINE.md) · [方向与资产索引](docs/art/ART_DIRECTION.md) · [青衣萧炎](docs/art/ART-17.md) · [萧家后山](docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) |
| 客户端与技术美术 | [客户端交接](docs/engineering/README.md) · [TA 交接](docs/tech-art/README.md) |
| 剧情与演出 | [世界观与章节规划](docs/narrative/WORLDBUILDING.md) |
| QA | [后山专项验收](docs/qa/GD-07/README.md) · [第二关三局试玩与调优](docs/qa/ACCEPTANCE_LIST.md) |

## 第一关范围

[M1](docs/project/M1.md) 包含一名角色、一处修炼场、一个活动木桩。按[路线](docs/project/ROADMAP.md)，拜师、成人礼、退婚及串联留在本关后续阶段。[魔兽山脉](docs/design/LEVELS/MOUNTAIN_TRIAL.md)是第二关设计资料。基础战斗回归使用 `Doupo.Core.CombatRules`。
