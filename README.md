# Doupo

《斗破苍穹》UE 5.8 第三人称动作 RPG。首个综合可玩样板为第一章第 1 关「乌坦城 · 萧家后山修炼」。

**[项目任务清单](docs/project/TASKS.md)** 记录每项工作的负责人、状态、完成条件和交付依据。新对话从 [协作约定](AGENTS.md) 和对应专业入口接手。

## 打开工程

安装 Git LFS 后用 `git lfs pull` 取回二进制文件。正式客户端源码在 [Source/Doupo](Source/Doupo/)。首次使用请按[客户端交接](docs/engineering/README.md)编译 DoupoEditor，再打开 [Doupo.uproject](Doupo.uproject)。启动地图使用引擎模板，主工程暂未接入可玩关卡。

- [青衣萧炎制作方案](docs/art/ART-17.md) 待制作人通知启动。[白衣版资产已清理](docs/art/ART-18.md)，主工程暂时没有角色预览。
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
| 主策划 | [战斗设计与键位](docs/design/COMBAT.md) · [技能](docs/design/SKILLS.md) · [成长](docs/design/CHARACTER_GROWTH.md) |
| 关卡与 Boss | [魔兽山脉试炼](docs/design/LEVELS/MOUNTAIN_TRIAL.md) · [紫晶翼狮王](docs/design/BOSS/AMETHYST_LION.md) |
| 数值与手感 | [战斗数值](data/combat_params.json) · [手感基线](docs/design/COMBAT_FEEL.md) |
| 美术 | [制作规范与交接模板](docs/art/ART_PIPELINE.md) · [方向与资产索引](docs/art/ART_DIRECTION.md) · [青衣萧炎](docs/art/ART-17.md) · [萧家后山](docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) |
| 客户端与技术美术 | [客户端交接](docs/engineering/README.md) · [TA 交接](docs/tech-art/README.md) |
| 剧情与演出 | [世界观与章节规划](docs/narrative/WORLDBUILDING.md) |
| QA | [验收、三局试玩和调优记录](docs/qa/ACCEPTANCE_LIST.md) |

## 首个可玩目标

操控乌坦少年萧炎在后山修炼，移动、徒手普攻、闪避，以吸掌拉近训练靶并接八极崩。见[首个样板验收](docs/project/MILESTONES.md)。保留[魔兽山脉](docs/design/LEVELS/MOUNTAIN_TRIAL.md)白模用于战斗回归。
