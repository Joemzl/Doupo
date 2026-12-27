# ART-29 萧炎 · 少年期 · 青衣 | 精修前技术检验

适用第一章 1-3，PM-28。TA 与主美动态验收前仅做离线可行性试验。试身为 7b34449 的 63 件 Study，接件为 [Hem03](../Hem03/README.md)，[接缝及位移条件](Seams.md)。未发布正式网格、材质、UV 或烘焙。角色岗交 TA-10、主美与制作人。

## 翻边试排

[分件与槽表](uv.json) · [按面序角点](corners.npz) · [扩色试样](EdgeTrial.png) · [复核脚本](../../edge_preflight.py)

- 原近零面积均为八件 1.7 mm 翻边。按新点到旧点距离与挤出厚度的差、两三角共享两旧点的关系恢复 2,847 段。带尾 194 个新点对应 195 段，保留分支切口。只取最近点会错配左袖、领口、带尾三处。保留 [原面索引与腕领风险](../SurfaceB/README.md)，不重排顶点。
- 原退化面为左右袖 552 / 560、左右袖口各 544、领 876、带尾 390、前后摆 1,296 / 932。独立临时 UV 图层按边长 1.1 px/mm 排列，宽至少 3 px，厚度方向 4 px。18 条、11 行，各留 8 px 扩色。读回 5,694 面最小 6 px²，近零与负绕序均 0，原外层逐角坐标完全不变。NPZ 的键为去掉 QY_ 的物体后缀，数组为从 first_face 起的三角×3角×XY，以左下原点 2048 像素格计。未拼进已有 UV0，禁止直接覆盖。
- 预留矩形合计 395,680 px²，占一套 2K 的 9.43%，整行保留时需 2048×220。正式要先腾出衣装图集空间或重排。EdgeTrial 是透明底临时边条，按旧面边缘向内最多一像素取色，Detail 取材质常色。先将 sRGB 字节转线性，再经 Standard 存 PNG，线性回读最大绝对差 0.00325 以内。create-game-assets 的 asset_report 检查 2048² RGBA 通过。只试了底色传递，未做全图遮挡、mip、切线法线或 ORM 烘焙。

## 面数与导入

- 按 TA fit_mesh.py 的三槽分配，Head 77,463、Cloth 161,653、Detail 63,950，合计 **303,066 三角**。比 300,426 多 2,640，对应前后补边各 840 与内衬 960。保留三件及眼、手、侧衩、腰结。两套 2K 分头和衣装，各 BaseColor 用 sRGB，Normal 与 ORM 用线性，法线绿通道只转换一次，ORM 依次遮蔽、粗糙、金属。Detail 走 FitColor，虹膜继承 IrisColor。仅核分配规则，UE 端重导、压缩及动态交 TA。
- [面数预估候选](budget.csv) 及 [筛选脚本](../../budget_probe.py)。仅查靴和靴口的非形态平缓区，排除 38 mm 以下鞋底、边界、UV 分缝、邻面法线点积低于 0.94 的候选及明显混权。限制候选边 8 mm、权差 0.01，替代后面朝向和 UV 符号须保持，拟移除点不相邻。筛出 1,409 个候选，按点至原邻面平面最大偏差从小到大取 1,320 个，左 / 右靴口 413 / 418、左右靴 233 / 256，最大 0.271 mm。每个内部折边理论减两三角，**估计可回到 300,426**。未折边，不是 Hausdorff 误差或最终面数证明。正式先清隐藏重面，再按缺额逐批试减并保护靴外轮廓、纹样和踝部变形，不要直接执行整张表。
- Blender 5.3 本机脚本段计时，临时 UV、边色与读回约 1.11 秒，预算筛选约 1.18 秒，均不含冷启动。人工预估正式翻边与带根 2–4 小时，鞋靴及隐藏面局部重拓扑与映射 2–4 小时，重排、试烘和审边 4–8 小时。待动态放行、TA 定版权重与 39 键后重估，未含返工与 UE 验收。

## 复跑

从本树根对试身私有副本执行，d 指 Model/ART29，fit 指 7b34449 试身。分别传不存在的输出目录和 CSV 路径。

```powershell
& $blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 $fit --python "$d/edge_preflight.py" -- $newFolder
& $blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 $fit --python "$d/budget_probe.py" -- $newCsv
```
