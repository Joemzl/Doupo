# ART-10 · 自备四视图与后山灰盒试验

2026-12-26 · 主美 · 基准 [ART-09](ART-09.md) · 本次试验独立于正式资产。原画与四视图由项目侧提供，MagicLomix 只安排 Tripo 建模。旧场景验证已退役，完整记录见 Git 版本 `1200158`。

| 路线 | 已验证 | 验收边界 |
| --- | --- | --- |
| 项目四视图 → MagicLomix → Tripo | 项目渲染四视图，离线校验 5 节点、4 连线的工坊编辑请求，读回历史 GLB | 后续在工坊确认画布和 H3.1 成功回执，结算状态仍未知。H3.5 另见 [ART-12](ART-12.md) |

## MagicLomix 1.4.7 与 Tripo H3.1

[工坊内核查指令](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/WorkshopCheck.txt) · [编辑请求](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Tripo.mutations.json) · [四视图](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/)

| 正面 main_view | 背面 back_view | 角色左侧 left_view | 角色右侧 right_view |
| --- | --- | --- | --- |
| ![正面](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/main_view.png) | ![背面](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/back_view.png) | ![左侧](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/left_view.png) | ![右侧](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Views/right_view.png) |

- 使用 [ART-08 造型副本（已清理）](ART-18.md) 的 LP_Sash，Blender 在第 1 帧隔离渲染 4 张 1024² 正交图。用于验证自带多视图接线，未新画角色或运行工坊生图。布结位于角色右前方，正面在画面左边。
- 从旧腰封配方核对目标端口及高模参数。新测试的编辑请求包含 4 个 input.image 直连 1 个 gen3d.image_to_high，目标为 sanqian:tripo-3d-h3.1，面数上限 80,000，UV、PBR、纹理开启。文件只含 mutations，需由软件内 Agent 通过 query_nodes 核对当前合同，在新画布创建返回的 relative_path 上应用。它不是可直接打开的 .artflow.json。未改工坊库、注册表或原配方。
- Windows 桌面工具登录失败，错误 1385。内置 CLI 的 `magicstudio chat --new-window --mode agent` 返回 0，但用户只看到欢迎页，未检出新配方或检查回执。未确认内置 Agent 收到请求。原配方三次失败记录出现 team_credit_limit。用户截图的免费积分选中状态及当时余额 3,469，无法单独证明该节点能用免费积分。
- 在 Blender 空场景读回 [ART-09](ART-09.md) 对应的历史 consumer.glb，哈希与历史 revision 一致。1 个网格、44,550 顶点、79,014 个三角面、1 套 UV、1 个材质，Color、NormalGL、ORM 均为 4096²。此结果只证明历史输出可打开。
- 接手时在 MagicLomix 的内置 Agent 中使用上方核查指令，确认独立画布 Doupo_ART10_Sash、四路接线、实时选中免费积分、Tripo 节点可用范围与预估消耗。若仅限团队、扣费不明或可能切换其他额度则停。条件满足后仅运行一次 m_sash，核对实际积分变化、作业 ID、输出路径和 GLB 几何。角色美术复查方向、布结、腰孔和比例。
