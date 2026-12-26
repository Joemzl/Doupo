# ART-20 · 主美交接与建模链路核查

> **后续验证**　[ART-22 古戒](ART-22.md) 实测已通过自动点击、运行回执、文件归档和 Blender 读回。下文未验证项按 ART-20 当时状态记录。计费和批量执行仍未确认。

> **ART-21 清理后状态**　用户已要求删除本次 H3.5 腰封。本机模型和专属元数据已移除。下文的 `FileOK=true` 是清理前记录，复查旧回执时应为 `FileOK=false`。四视图仍匹配 4/4，自动提交测试可直接用四图建新画布，无需白衣模型。旧画布有历史作业，禁止重复提交。另一个 H3.1 样件仍可用于只读归档测试。

2026-12-27　主美与一名独立调研子 agent 交叉核对历史回执和本机产物。主美另用 Blender 5.3.0 做了临时取回与读回测试。本轮没有提交生成、消费额度、启动 UE 或修改正式资产。

## 新主美先看

跨章节接手先读[美术制作与交接规范](ART_PIPELINE.md)和[资产索引](ART_DIRECTION.md)。本页记录单次工具验证，场景当前状态见[萧家后山](ENVIRONMENTS/XIAO_FAMILY_HILL.md)。

主美负责造型基准、视觉规范和实机审美验收。角色美术负责网格，TA 发布绑定，动作使用绑定副本，客户端负责集成。范围和最终体验由用户决定，**制作人通知后才启动青衣制作**。接手时先看 [协作约定](../../AGENTS.md)、[项目首页](../../README.md) 和[任务清单](../project/TASKS.md)。

- 第一章第 1 关只准备「萧炎 · 少年期 · 青衣」。[概念稿 v01](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png)已确认脸型和发型。青衣方向已选，衣装细节、建模四视图、三维与实机表现待验。[ART-17](ART-17.md) 只是一份制作方案。[白衣版](ART-18.md)已清理，只留问题教训，不能作为占位或返修底稿。
- [漫画参考](ART-15.md)以用户提供的漫画为准。萧炎采用后期画风，剧情年龄按出场时期。萧宁、云山等后期缺少参考的人物可取前期画风。[ART-19](ART_DIRECTION.md#重要角色的时期与服装)要求重要角色按角色、时期、服装分层并标明适用剧情。
- [工具分工与操作入口](ART_DIRECTION.md#建模工具与交接)已确定。角色用 MagicLomix，场景用 AGE Studio + Genesis。正式资产需要分别通过角色或场景岗位、TA 与实机验收。

## 哪些步骤实际跑过

| 环节 | MagicLomix · Tripo H3.5 | AGE Studio · Genesis |
| --- | --- | --- |
| 提交 | 用户在选中个人积分的画布手动运行。Codex 已验证预检和按钮支持 Invoke，未实测自动提交成功 | 既有工作流修订 2 完成建场景、构建和 portable 导出。修订 1 虽报成功却没有场景 |
| 产物 | 腰封 GLB。回执显示复用，不能确认是全新推理或实际扣分 | 后山灰盒 glTF，封装为项目内 GLB |
| 取回到项目 | 本轮从工坊复制到项目 Saved 临时目录，核对哈希并成功导入 Blender，已清除临时副本 | [ART-10 源目录](../../SourceArt/Environments/XiaoFamily/ART10/)保留 Genesis 源码、工作流和 GLB。[ENV-01 副本](../../SourceArt/Environments/ENV01/HillCourt.glb)与原 GLB 哈希一致 |
| UE | 此腰封无骨骼，未验证整角、绑定或 UE 导入 | [独立 UE 工程](../../Handoff/ENV01/README.md)已有 5 个网格和 3 个材质实例。[CL-07](../engineering/CL-07.md)记录的是外部客户端样板。主工程未入库 |

## 复核证据与剩余工作

**MagicLomix**　按 [ART-12](ART-12.md) 用 [Check-SashRun.ps1](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Check-SashRun.ps1) 指定 `-FlowId Doupo_ART12_Sash_H35`。运行 `5d930295-6a8a-42c9-9ee5-29042845dbc4` 四路输入匹配，节点与云端均 succeeded，`FileOK=true`、`reused=true`、`settlement=unknown`。回执所指 `original.glb` 共 16,276,324 字节，SHA-256 为 `B5444E38CAC347AA9FB3230571D493182492B2C196A31BBAA6497212A08C45D0`。临时副本读出 1 个网格、78,916 个三角面、1 个材质和 3 张 4096 × 4096 内嵌贴图。

[Invoke-TripoPanel.ps1](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1) 依赖已打开的画布与选中节点。单次调用后最多等 30 秒查本地计划。回执脚本只认两张腰封画布。下一步可先用现有回执验证按运行 ID 查产物、校验、归档和防覆盖。新画布自动点击须等获准的单笔任务实测，记录新 ID、云端终态、文件与账单。超时先查历史，避免重复提交。

**AGE**　[ART-10](ART-10.md) 的 `doupo-art10-genesis-probe` 修订 2 有本机回执 `Saved/ART10/receipt2.txt`。两份 GLB 的 SHA-256 均为 `B26AB2DAFE731EC7FBAFCAF7178933FD59CF90022C9888334BDDAE1BE08CB2B9`。本轮 Blender 读出 5 个网格、356 个三角面、3 个材质、无贴图。历史 [UE 导入日志](../../Handoff/ENV01/import.txt)及[资产清单](../../Handoff/ENV01/ue.json)可查。现有本机 `Saved/ART10/pack.py` 固定路径且只处理单缓冲无贴图样件。后续应在独立目录验证带贴图的场景归档、重开和材质还原，避免覆盖灰盒。
