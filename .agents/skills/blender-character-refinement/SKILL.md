---
name: blender-character-refinement
description: 在 Blender 局部精修已有角色模型、排查 AI 原模瑕疵或审查修前修后差异时使用。定位发肤串色、面颊折痕、眉眼与唇角问题，核对几何、UV、贴图和多视角同光证据。工坊生成、绑定和 UE 导入另走对应流程。
---

# Blender 角色局部精修

先区分只读诊断、获准实施的局部修改和正式重拓扑。项目内按[美术规范](../../../docs/art/ART_PIPELINE.md)和[资产索引](../../../docs/art/ART_DIRECTION.md)核对角色、时期、服装、任务范围与确认稿。**最高视觉标准是用户确认稿**。好看的旧模型只供定位保留项。收到诊断或复核任务不主动改件、重投工坊或进入绑定。

## 执行顺序

1. **定基线。** 读回本地原件和此次修前版，记录提交、摘要、采用部件与差异。确认稿、原件和修前版可能是三个不同输入。主美列清保留项、问题机位、允许修改的面区和受保护区域。禁止拿其他头部替换来完成局部修复。
2. **先找原因。** 角色美术在工作副本上做[分层诊断](references/defect-diagnosis.md)，比较同姿彩色、灰模、基础色和法线。按实际表面定位，不把二维红框投到遮挡物背后的脸或耳朵上。
3. **只修命中的层。** 涉及眼、眉、脸颊和嘴角读[面部处理](references/facial-refinement.md)，涉及鬓角、刘海、耳后或发肤混色读[发束边界](references/hair-skin-boundary.md)。先做问题角度的小样，检查两侧和相邻区域，再合入同一个可编辑源。出现新退化就撤回责任层。
4. **交叉检查。** 角色美术重开合样，TA 按[工具说明](references/checks.md)查边界、纹理与依赖，主美亲自看同光原帧和对照板。看不清的角度单列，不能把几何通过写作外观通过。核对原流程的返修次数与审批权限，按当前任务停止。
5. **收口。** 保存可编辑源件、必要依赖、最终板和简短验收记录。列出版本、保持不动的特征、实际改动和可见残留。保留原件及已被引用的证据。只清理已核对归属、已可复验的本轮临时稿。

## 本地工具

以下脚本不保存输入模型。普通 Python 用于拼板，Blender 后台用于读取真实三维数据。先读[运行示例和限制](references/checks.md)，需要已验案例时看 [ART-30 青衣原头](examples/ART30.md)。脚本检查和出图，具体绘制、网格选择与曲面调整由角色美术在模型上完成。

| 目的 | 入口 |
| --- | --- |
| 网格、主 UV、贴图摘要、相机及外部依赖 | [inspect_asset.py](scripts/inspect_asset.py) |
| 同序基础网格的位移、拓扑、法线、贴图差异 | [compare_geometry.py](scripts/compare_geometry.py) |
| 指定图层、图像尺寸及局部纹素密度 | [audit_uv.py](scripts/audit_uv.py) |
| 正面、人物左右 38° 与 90°，可加背面，均含灰模 | [render_comparison.py](scripts/render_comparison.py) |
| 校验同批原帧与确认稿，等比拼板和局部放大 | [build_review_board.py](scripts/build_review_board.py) |
