# 萧炎 · 少年期 · 青衣 | UV04 全身导入验证

第一章 1-3，PM-28。锁定 [Body04](../Body04/README.md) cb020d9，按 TA-10 32baa83 第四步接口。**可交 TA 复核 UV0、三槽、分裂法线和切线，待主美审密度。全身未烘，缩小串色风险未消。** [Bake03](../Bake03/README.md) 是单独供颈袖腰带联测的两区合样，贴图不可套到 Atlas04。

[编辑库](UV04.blend) · [棋盘总览](Proof/Proof.png) · [右衩](Proof/RightSlit.png) · [头颈](Proof/Portrait.png) · [衣袖](Proof/Cuff.png) · [按件密度和槽数](parts.csv) · [头部布局](Portrait.png) · [衣装布局](Arms.png)

## 数据和接入

- UV04.blend SHA-256 `1a9151bc85c62bc179cc7e51efab7a0988180492c8e5150cb2ebc7b2072c0238`。追加集合 ART29_UV04。63 件，155148 点、300426 三角，39 个非 Basis 键。空场与 Body04 逐项比对原坐标、面角点号、所有形态键和原 UV 完全相同，未移动任何点。无骨架与动画。保留靴口映射和后摆新弧，未再打 P1。
- [Layout.npz](Layout.npz) 用对象名索引，值为每个原 loop 的二维浮点像素坐标，左下为零，除 2048 用于 UV0。物体名接 _loops 是三角至三原 loop 号，_faces 为三角至原多边形号，_chart 为三角至分区内从 1 起的 UV 岛号，_slots 是原材质类别下标。含四边形的补片和内衬已按连续条排，保留四角和原三角化回读。用 [Slots.npz](Slots.npz) 对象名键按**原多边形号**取推荐导入槽，0 Head 94321、1 Cloth 151607、2 Detail 54498 三角。Detail 留原 FitColor 字节约定，IrisColor 和高光原样。顶点色件也分到唯一 UV 岛以便查错，不额外占第三套图。颜色在 TA 合并前按原槽和各件源材质读取。
- [Frames.npz](Frames.npz) 对象名加 _normal 为每角局部空间分裂法线，_tangent 是 XYZ 和 bitangent_sign，_seam 每行为共边两侧按同一端点方向的四个 loop 号，_sharp 为硬边两点。共 49,892 对 UV 接缝和 3,122 条锐边。跨物体连接与权重范围见 Body04。优先整块复制 mesh，按组名还原已核权重。原 UVMap 留给源色。只在试导副本把 Atlas04 单独保留并改名 UVMap，设为 UV0 与渲染通道，重算 MikkTSpace。空场置换及逐角比较可复用 body_uv_check.py。不得在原绑定上重算法线。
- 原有 9 个零切线角点涉及右卷袖、前摆、两掌、左裤和右睑缘。先将问题法线向面法线混合 18%，数字精度下仍退化的掌缘采用固定种子的微小单位方向偏转并重算相邻角。累计触及 11 个角，最大分裂法线变化约 12.49°，位置不动。详见 [零基清单](frames.json)。新库回读 898638 角，切线长度误差均 <0.001，重新作为 UV0 计算的切线向量与存档最大差 2.86e-7 以内，法线和符号一致。[逐件结果](Proof/readback.json) 在 Blender 源空间测，UE 侧缩放、压缩和蒙皮后须复验。颏底采用 Body04 原分裂法线，后续按 TA 颏底单独实测决定正式法线，不把材质问题补进底色。

## 密度和限制

| 2048² | 三角 | 岛 | 三角面积覆盖 | 正交叠 | 无中心覆盖 | 最小面积 px² |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Portrait | 136147 | 5065 | 55.67% | 0 | 0 | 1.07991 |
| Arms | 164279 | 11310 | 43.46% | 0 | 0 | 1.07986 |

面积开方计算等效像素/mm，头 2.28，颈 2.84，袖 0.96–0.98，右卷袖 1.06，腰封 1.20，带尾 1.21，后摆 1.12。完整分位见 [density.json](density.json)。7 张 920² 实物棋盘经 create-game-assets 校验。右衩下弧点位与锁形一致，白边原取色 UV 保留，尚无正式烘出白边可作动态验收。

每岛 4 格对齐，较大岛留 3 px，小岛 2 px。按实际三角内部中心和岛归属测到 1²。512² 及以上邻岛混入与压力偏差均为 0。256² 时两区分别有 14,061 和 19,356 个核心像素落入含邻岛的缩小块。见 [atlas.json](atlas.json)，每级三数依次为异岛、双线性压力色偏差 >1% 和 >10% 的原图覆盖像素数。全身紧排的碎岛及缩小风险高于局部试样，尤其 128² 首屏。应在实烘前按分区高反差复排或合岛，不能用这轮无交叠结果证明低级 MIP 通过。不增大贴图、不禁止流送。全身色图须等制作人放行。

## 离线复跑

从本树根执行，$d 指 Model/ART29，$w 为本树 Saved/ART29 下新目录。Blender 5.3 后台工厂模式、禁自动执行、离线。Python 需 NumPy、SciPy、OpenCV。最后两步的输出分别对应本目录和 Proof/。

```powershell
& $blender @blOpts --python "$d/body_layout_read.py" -- "$w/input"
python -B "$d/body_density.py" "$w/input" "$w/parts"
python -B "$d/body_layout.py" "$w/input" "$w/parts" "$w/atlas"
& $blender @blOpts --python "$d/body_frames.py" -- "$w/atlas"
python -B "$d/body_atlas.py" "$w/atlas" "$w/analysis"
& $blender @blOpts --python "$d/body_uv_check.py" -- "$w/atlas" "$w/proofs"
```
