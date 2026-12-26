# ART-18 · 白衣萧炎清理记录

2026-12-27　白衣版已从 Doupo 工作区移除。旧任务里的验收、迁移和修补说明仅记录当时的工作。青衣版按 [ART-17](ART-17.md) 等待制作人通知。

## 清理范围

| 位置 | 删除内容 | 文件数 |
| --- | --- | ---: |
| `SourceArt/Characters/XiaoYan` | 白衣设计图、分件和整模、绑定、贴图、导出件、AGE 角色试件、带模型的动作工程及专用工具 | 298 |
| `Content/Doupo/Characters/XiaoYan/Wutan` | 静态预览、材质、三张贴图 | 5 |
| `Handoff/TA05` | 旧版 UE 迁移工程及其内容 | 62 |
| `Saved` | ART02、ART08、ArtReview、ART13、TA、TA04、TA04Sleeve、TA04UE、TA05 的白衣专用输出 | 757 |

共删除 1,122 个文件，合计 1,810,419,056 字节。删除前核对过文件清单、目录边界和 Git 跟踪状态。文件未纳入当前 Git 版本，未留白衣资产备份。ART-08 的修补法线及 TA-05 的迁移源均已失效。

## 留下的工作成果

- [青衣概念稿](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png)与漫画参考库不变。[制作前检查](ART-17.md#白衣版暴露的问题在哪一步拦住)记录眼区、发领、衣摆、腋下烘焙和拳面接触问题。
- [ANIM-01 动作库](../../SourceArt/Animations/Archive/ANIM01/ANIM01_ActionOnly.blend)只保留独立动作与参考骨架数据。用 Blender 的“追加”读取 Action 下的 `ANIM01_Idle_Run_Straight` 和 Armature 数据。取段见[原始帧表](../../SourceArt/Characters/XiaoYan/Wutan/Animation/ANIM01/README.md)。不能直接当作青衣绑定或已验收动作。
- [ART-10 工坊测试](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/)保留调用脚本、回执和独立腰封测试图，供核对多视图输入。青衣造型不沿用该腰封。

## 验证与边界

重新读取动作库，与提取前的 37 根骨骼名称、层级、参考矩阵及 259 条曲线、34,188 个关键帧比对一致。网格、材质、图像数量均为零。清理前后核对了动作库、青衣稿和两份工坊脚本的 SHA-256。

清理后主工程 Content 下无残留资产，工程描述与 Config 中未找到旧角色引用。未启动 UE 运行验证。仓库外的客户端副本及在线工坊不在本次清理范围内。未修改场景和特效交接工程。
