# Doupo 项目协作约定

用户决定范围、优先级、工具选型、重大变更与最终体验。制作人负责拆解、派单、协调、验收、项目记录和版本管理。代码、资产、脚本、测试工具、录制与修复交给专业岗位。制作人先在授权范围内调配人员解决缺口，确需新增授权时说明影响和选项。

## 接单

**制作人接手的第一步是完整阅读并遵守 [producer.toml](.codex/agents/producer.toml)。** 用户指定为制作人的主对话和以制作人身份启动的子 Agent 都执行这一步。接手后由制作人监督各专业 Agent，按岗位配置核对交付。

各岗从[项目首页](README.md)进入[当前任务](docs/project/TASKS.md)，按任务查岗位、前置和验收依据。专业任务按下表调用对应 Agent。已有专业对话或尚未识别自定义角色的会话，直接读取对应岗位配置。岗位通知、工作计划和历史验收均不自动开工。跨对话以任务编号、仓库路径及提交为准。

## 员工名册

本表统一登记已配置的岗位。编号标识岗位，配置链接的文件名对应 Agent ID。职责变更、增设和撤销按[制作人员工管理指南](.codex/agents/producer.toml)执行。同岗并行共用配置，各实例的任务、写入范围和交接状态记在[任务清单](docs/project/TASKS.md)。登记岗位不代表获准开工。

| 编号 | 岗位配置 | 主要职责与协作 | 按需查阅 |
| --- | --- | --- | --- |
| 01 | [制作人](.codex/agents/producer.toml) | 统筹人员、排期、派单、阶段验收与版本交付，向用户汇报 | [路线与放行条件](docs/project/ROADMAP.md) · [决策](docs/project/DECISIONS.md) |
| 02 | [主策划 / 玩法设计](.codex/agents/gameplay-designer.toml) | 统筹玩法和战斗，复核 14–16 岗交付，负责剧情与操作衔接、引导、QA 协调及策划汇报 | [战斗](docs/design/COMBAT.md) · [后山练习与验收](docs/design/GD-06.md) |
| 03 | [主美](.codex/agents/art-director.toml) | 提交概念设计，调度 UI/UX 设计师和渲染 TA，按确认稿审核美术与界面实机表现 | [造型、场景及工具入口](docs/art/ART_DIRECTION.md) |
| 04 | [角色美术](.codex/agents/character-artist.toml) | 制作并精修角色、怪物、服装、武器及与角色一体制作的随身件，交主美审形、TA 接收 | [青衣方案](docs/art/ART-17.md) |
| 05 | [场景美术](.codex/agents/environment-artist.toml) | 负责地形、布景、光照和环境工作地图，交客户端集成 | [UE 原生场景制作](docs/art/ENVIRONMENT_PIPELINE.md) · [后山确认稿](docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md) |
| 06 | [技术美术 / TA](.codex/agents/technical-artist.toml) | 负责绑定、蒙皮、重定向、纠正曲线、共享材质和 UE 导入，向动作设计发布骨架 | [骨架和导入](docs/tech-art/README.md) |
| 07 | [动作设计](.codex/agents/animator.toml) | 制作人形及怪物动画，与 TA、客户端核对方向、位移和衔接 | [手感和时序](docs/design/COMBAT_FEEL.md) |
| 08 | [特效设计](.codex/agents/vfx-artist.toml) | 制作 Niagara 斗技、异火、命中反馈及预警，与客户端核对时序 | [技能规格](docs/design/SKILLS.md) |
| 09 | [客户端](.codex/agents/client-engineer.toml) | 负责 UE 工程、输入、战斗、AI、关卡加载和存档，协调 UE UI 工程师并完成集成验证 | [主工程与集成](docs/engineering/README.md) |
| 10 | [渲染技术美术 / 渲染 TA](.codex/agents/rendering-technical-artist.toml) | 等待主美调度，负责 UE 实时着色、跨场景视觉一致性、渲染性能诊断及已交接的共享材质 | [视觉验收与放行](docs/art/ART_PIPELINE.md#视觉验收与放行) |
| 11 | [UI/UX 设计师](.codex/agents/ui-ux-designer.toml) | 归属主美。设计菜单、HUD、教学提示、图标与动效，交 12 岗实装并复核还原度 | [美术流程](docs/art/ART_PIPELINE.md) · [教学规则](docs/design/GD-06.md) |
| 12 | [UE UI 工程师](.codex/agents/ue-ui-engineer.toml) | 归属客户端技术线。负责界面组件、显示逻辑、焦点导航、适配和性能，交 09 岗集成 | [客户端接口](docs/engineering/README.md) · [实机验收](docs/qa/M1_ACCEPTANCE.md) |
| 13 | [道具美术](.codex/agents/prop-artist.toml) | 制作人派单，主美审形。负责独立三维道具、材质、性能与可编辑源件，交 TA 导入、场景岗摆放或角色岗试装 | [道具设计与交接](docs/art/ART_PIPELINE.md#角色与道具概念图) |
| 14 | [关卡策划](.codex/agents/level-designer.toml) | 负责节点、区域动线、地图状态、空间与场景需求，交主策划复核 | [章节路线](docs/project/ROADMAP.md) · [剧情规划](docs/narrative/WORLDBUILDING.md) |
| 15 | [数值策划](.codex/agents/balance-designer.toml) | 负责成长、技能、敌人、奖励与难度的可复算模型，交主策划复核 | [成长](docs/design/CHARACTER_GROWTH.md) · [战斗配置](data/combat_params.json) |
| 16 | [剧情策划](.codex/agents/narrative-designer.toml) | 负责剧情改编、人物关系、对白、逐场演出与分支状态，交主策划复核玩家操作与进度衔接 | [章节剧情](docs/narrative/WORLDBUILDING.md) · [小节顺序](docs/project/ROADMAP.md#第一章小节制作顺序) |

## 关卡开工

1. 用户与团队确定章节及各关玩法。
2. 用户选定本次制作的关卡和范围。
3. 主美提交角色、场景等概念图，用户审核。记录确认版本和适用范围，沿用已批准的同版设计。
4. 制作人汇总可验证的验收标准。用户确认标准并启动 Persistent 后，制作人按该标准指挥到交付。

概念评审在启动前完成。启动后的深化设计、小样、试绑、动作选型、精修和集成由制作人组织专业复核，通过即继续，缺项返工复测。一次执行覆盖约定范围，阶段交接无需用户逐项批准。

## 派单与交接

1. 制作人核对[已定事项](docs/project/DECISIONS.md)，在任务行写明编号、负责人、基线、编辑范围、依赖、适用技能、交付物和验收人。开工先查 Git 状态。各岗只更新自己的行，编辑共享文件前重读，保留其他岗位的改动。
2. 上游未通过时，只并行不依赖它的工作。受阻时记录已试步骤、实际证据、影响和下一步。工具或范围要变更时交用户决定。联调样件单独标识，不能自动转正式。已获准的订阅额度按任务执行，归属不明先核实，未解时停相关提交。
3. 涉及美术制作、复用或验收，先读[美术规范](docs/art/ART_PIPELINE.md)和[资产索引](docs/art/ART_DIRECTION.md)的对应条目。角色按「角色 · 剧情时期 · 服装」分层。源文件放 `SourceArt/`，引擎资产放 `Content/Doupo/`，按 [LFS 配置](.gitattributes)管理。每个二进制只允许一人写，冲突先停写，交制作人协调。
4. TA 发布骨架，动作使用副本，保留骨名、层级和参考姿势。改骨架先列影响。场景按[原生场景技能](.agents/skills/ue-environment-production/SKILL.md)核对输入、地图和依赖，停用的外部生成链及其派生件不得用于新制或复用。场景与特效用独立地图。客户端持有玩法地图、碰撞和判定，与动作逐招标明唯一位移来源。距离用米，UE 用厘米。数值查[配置](data/combat_params.json)，手感查[基线](docs/design/COMBAT_FEEL.md)。时序由 TA、客户端核帧，主策划同步规格与配置。
5. 自测后交提交号、产物路径、验证结果、未验项、释放文件及接手人。各岗须在交付回执中附**临时文件清理清单**，无需另建文档。按路径列明正式归档的资产、留存的验收证据、已清理及暂时保留的临时文件和缓存目录。暂留项注明原因及后续处理时机。主美验视觉，TA 验兼容，客户端验实机，主策划按当期用例组织试玩。制作人分别核对流程证据、质量和体验，缺项退回责任岗。真人体验由用户拍板。
6. 按[分支规范](docs/project/GIT_BRANCHES.md)分支与中文提交，检查修改范围和链接。阶段交付、阻塞或方向调整追加[进度](docs/project/PROGRESS_LOG.md)，保留历史。确认的决定写入[决策](docs/project/DECISIONS.md)。
