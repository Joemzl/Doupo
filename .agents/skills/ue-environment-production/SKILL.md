---
name: ue-environment-production
description: 斗破苍穹项目的 UE 原生场景制作与交接。用于按确认稿选材、搭建或优化独立环境地图、验证玩家视角和路线、组装场景增量及复核性能。单独的角色绑定、动作或玩法代码任务沿用各自岗位流程。
---

# UE 原生场景制作

从项目根目录的 [任务清单](../../../docs/project/TASKS.md) 确认岗位、关卡、版本与编辑权。按[场景工作流](../../../docs/art/ENVIRONMENT_PIPELINE.md)执行本次授权的部分。流程整理、审图或调研不启动制作。

- **新场景**　从[资产索引](../../../docs/art/ART_DIRECTION.md)找确认稿。没有确认方向时先整理漫画依据、玩家视角、布局与需要用户决定的差异。获准制作后，先盘点有据可查的本地与开放素材，实物近看，再用 Blender 做地标和接触面。在独立 UE 地图装配。旧外部生成链及任何衍生件均不作输入。
- **已有场景**　先核实能实际运行的基版和覆盖顺序。对照当前确认稿、正常玩家视角和本次问题帧，区分网格、材质、光照和镜头原因。保留原件，在副本实测改动。后山按[五图与实装](../../../docs/art/ENVIRONMENTS/XIAO_FAMILY_HILL.md)核对，跳过灰盒。
- **跨岗交接**　场景岗先交布局和净空，持有地图及布光。渲染 TA 由主美调度，在副本交迁移参数和独立包。客户端核碰撞、角色、唯一活动件、运行与打包依赖。核对模型或手形更换后的真实接触。禁止用旧工程自动预载弥补缺件。
- **复审**　用 [create-game-assets](../create-game-assets/SKILL.md) 审选材，[camera-systems](../camera-systems/SKILL.md) 核视线，[ue-rendering-review](../ue-rendering-review/SKILL.md) 按真实帧诊断。性能任务按 [performance-optimization](../performance-optimization/SKILL.md) 同条件复测，区分回收停顿、流送与 GPU 耗时，另列临时文件清理。录像与计时分场。
- **结论**　报告已加载的版本、同机位前后、与确认稿的差距、最差路段、性能变化、证据位置、可回退版本与未验范围。独立试景、可试玩、用户终验分别记录。
