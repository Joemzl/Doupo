# ART-22 · 萧炎 · 少年期 · 青衣配件 · 黑色古戒

第一章第 1 关后山修炼的道具测试。只验证 MagicLomix 的 Tripo H3.5 个人积分单次任务，不启动青衣角色制作。用户授权一次提交，不充值、不重试。本次画布已有运行历史，后续只读回执。

## 测试输入

参考用户提供的漫画 F284 颈间特写和 [ART-15](ART-15.md)。白绳独立，古戒保留深色中空圆环。为观察孔径和厚度变化，主美用 [Blender 脚本](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/ring_views.py) 生成同一模型的四张正交图。测试假定外径 26 mm、内径 18 mm、厚 7.2 mm，浅槽与材质为试验设计。图像规格 1024 × 1024 RGB，统一尺度与灯光。仅向工坊提供四张渲染图，未传漫画页或白衣资产。

![古戒输入图，按文件名排列，端口由清单指定](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/XiaoYan_Teen_QingYi_Ring_Views.png)

## 从打开画布到收到任务

1. 读取 [ART-12](ART-12.md) 的无历史配方模板，四张图按各自新 ID 入库。新建 `Doupo_ART22_XiaoYan_Teen_QingYi_Ring_H35`，四个图像输入直连 `m_ring`，按 `main_view / back_view / left_view / right_view` 各自匹配，不按预览拼图顺序接线。见[输入及配方哈希](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/manifest.json)。
2. 本机 MagicLomix 1.4.8 最初只有后台进程。用 `MagicLomix.exe --reuse-window <新画布.artflow.json 的绝对路径>` 打开编辑器。按窗口标题和选中标签核对画布，在工具栏调用「在智能体窗口中打开」。进入「智能体」后，用美术工坊首页与画布名完全一致的按钮打开对应画布，确认编辑器组 1 标签已选中。调用画布内唯一名为「模型生成」的 Group，显示配置面板。此步骤由本次会话用 Windows UI Automation 完成，原脚本本身仍只从已选中节点开始。
3. [项目提交脚本](../../SourceArt/Characters/XiaoYan/Wutan/Art/ART10/Invoke-TripoPanel.ps1) 先用 `-FlowId` 与 `-RecipeHash` 做预检，核对 Tripo H3.5、多视图 4/4、个人积分和面板底部按钮。用户确认后，再比对本地与入库四图，传入 `-SubmitOnce` 一次。保留 `Saved/ART12/<FlowId>.pending` 防重标记。工坊生成新运行 ID `15905def-6307-4236-b86e-0412e9de73b4`，由 running 进入 waiting_for_cloud。
4. [取回脚本](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/collect.py) 只读既有作业。指定该运行 ID，逐一核对画布、节点、模型与四个已提交输入。加 `--archive` 时只在回执成功、GLB 校验通过后写入项目，拒绝覆盖不同内容。[读回脚本](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/review.py) 在 Blender 内检查网格、UV、贴图及穿孔，并生成预览。

## 提交后核验

**项目脚本自动点击通过，云端及本地均成功。** 本机 2026-12-27 01:31:41 提交，01:34:16 写入完成记录，约 2 分 35 秒。仅一笔，未充值、未重试。工坊回执标记 `reused=true`，云端标记 `observed_original_request=true`，结算为 `unknown`。不能据此确认全新推理、实际扣分或订阅覆盖。自动打开、提交、等待、取回由本次会话分步编排，尚未验证无人值守批量任务。

[项目内 GLB](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/XiaoYan_Teen_QingYi_Ring_H35_v01.glb) · [几何检查](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/geometry.json) · [清单与输出哈希](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/manifest.json)

![从工坊 GLB 读回的古戒](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Tests/ART22/XiaoYan_Teen_QingYi_Ring_H35_v01_Review.png)

- 项目归档文件共 10,819,680 字节，与工坊回执 SHA-256 一致。重复读取同一回执确认文件未覆盖。Blender 5.3.0 读出 1 个网格、42,496 个顶点、77,738 个三角面、1 套 UV、1 个材质、3 张 4096 × 4096 贴图。
- 沿最薄主轴射线检测，戒孔贯通。16 个方向测得内外径比约 69%–70%，输入为 69.2%。厚径比约 26.6%，输入为 27.7%。原始输出未按实际毫米尺寸缩放。
- 分析副本以最大尺寸的 1e-7、1e-6 两档距离焊接重合点，均为一个闭合连通分量，38,867 顶点、116,607 边、77,738 面。欧拉示性数为 −2，普通单孔戒指应为 0，提示多出一处拓扑通道。原件未改。作为胸前小配饰，建议使用简单环形拓扑重建并降低贴图预算。未做穿绳、佩戴、UE 或实机验收，不能直接发布。
