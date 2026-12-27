# 萧炎 · 少年期 · 青衣 | 第四步局部样件 FaceP1

第一章 1-3，依据 ART-27 65a8a89、ART-28 fbd4881 和 ART-29 603bb1d 实体，经 TA-10 7b34449 试绑。主美与制作人复审造型，TA 独立接入。禁止覆盖已发试穿件、套用到正式资产或和 SkinB/C 的着色回调叠加。

[对照](Proof.png) · [造型副本](Portrait.blend) · [射线表](Rays.json) · [分区](Zones.json) · [逐面 UV](Zones.npz) · [接入脚本](../../face_wear.py) · [制样脚本](../../face_proof.py)

| 同姿部位 | 原样 | 候选 | 无光 | 世界法线 | 棋盘格 |
| --- | --- | --- | --- | --- | --- |
| 正闭 | [旧](Before_E006_Lit.png) | [新](After_E006_Lit.png) | [旧](Before_E006_Base.png) [新](After_E006_Base.png) | [新](After_E006_Normal.png) | [新](After_E006_Check.png) |
| 侧闭 | [旧](Before_E042_Lit.png) | [新](After_E042_Lit.png) | [旧](Before_E042_Base.png) [新](After_E042_Base.png) | | |
| 仰头 | [旧](Before_Up_Lit.png) | [新](After_Up_Lit.png) | [旧](Before_Up_Base.png) [新](After_Up_Base.png) | [新](After_Up_Normal.png) | |
| 腋侧及袖口 | [旧](Before_Arm_Lit.png) | [新](After_Arm_Lit.png) | [旧](Before_Arm_Base.png) [新](After_Arm_Base.png) | [新](After_Arm_Normal.png) | [新](After_Arm_Check.png) |

[睁](After_E000_Lit.png) · [半闭](After_E005_Lit.png) · [复开](After_E008_Lit.png) · [转视](After_E016_Lit.png) · [另一侧半闭](After_E077_Lit.png) · [闭](After_E078_Lit.png) · [仰头左](After_Up38_Lit.png) · [仰头右](After_UpN38_Lit.png)

## 定位与边界

- 比对 TA 2a986bd WearProof 原图和 SkinA 无光通道。闭眼白块主体是眼皮，含极少量外眦包面。E006、E042 的旧上、下眼皮第一命中合计分别 8672、5389，新 7888、4841。前后 0° 和双侧 38、60、75、90° 的闭眼眼白、虹膜、瞳孔和高光均 0。按 768 方图 x190–589、y320–461 每像素一条射线，含头发。在正面与 ±38° 另验睁、半闭、复开及四个转视时点，均见双虹膜。FBX 顶点值存在，UE 无光中 Detail 与 Head 取色不一致。候选按 TA 现行导出路径预编码顶点字节，睑面和面颊共用连续法线方向，眼组含球和睑整体后移 1.65 mm，青蓝虹膜收亮，保留双高光。相对键变化误差 <0.000004 mm。
- 仰头黑带来自头部原底色，鼻尖暗点受形面与照明影响。下颌与耳前按原肤色筛面，避开发束。调整下颌底弧、鼻尖和法线，头部最大位移 3.40 mm。颈胸共用渐变，旧绳戒压扁处内外面沿深度分离最多 3.99 mm，保留独立古戒和绳。隐层反向投影面仍有 1113，未删除或重拓扑。右肩黑线在无光也可见，按原青布采样修暗沟，保留原亮纹。未调整镜头、场地、全脸亮度、发型和手路。
- 抬头圆黑块已消，正仰下巴底部尚有小起伏，耳后仍需月光检视，领缘绳根有局部碎点。未经 UE 验证。Near60/M1_00030 原图的肩背、带尾、发顶、拇指需 TA 和客户端同角度再验，腰带不在本次精修范围。
- 两套 2048 方格为分区试排，Portrait 38548 面，Arms 48409 面。Zone 层供棋盘检查，UVMap 保持原状。数组为同名对象的像素坐标及 _faces 面索引。零面积、负绕序均 0，25 面小于 0.25 平方像素。眼角、腋下和领缘需继续理岛。未验整套重叠、扩边、mip 和烘焙。Normal 为着色法线方向图，未做正式切线贴图。40 张 768² 图经 create-game-assets 的 asset_report 及拼版检查。

## TA 接入

Portrait.blend 是 36 件无绑定检查库，集合 ART29_FaceP1。空场读回确认两图内嵌、无骨架与动作、Blink 和 Look 保留、试排 UV 与 NPZ 一致。仅用于检查源材质和网格。正式试穿需在新副本导出时执行一次下列调用，替换 wear_skin 原回调。先固定 B02 的裤摆、动作和手路，再作独立 A/B。不要合入检查库。

```python
patch = runpy.run_path(str(source / "face_wear.py"))
rig, mesh, info = fitmesh["assemble"](folder, wear=True, study=(patch["prep"], patch["color"]))
```

实测本地 fit_mesh.py 快照 46271b23 与 7b34449 Study 合并，22 骨、156468 点、303066 三角、三槽 76150 / 154247 / 71349，保留自定义法线。Study 的 32 键含双拳、Blink 和八 Look。需 TA 在 Wear02 完整 39 键副本重验顶点色、法线、眉尾与低仰头。回退从未打补丁的副本重导出。

复跑用 Blender 5.3 后台离线，传独立 7b34449 试身副本、[同前批](../PreflightB/Wear.md) compressed.json 和不存在的目录。相机为 WearProof 的头骨相对位置与 21° 视场，E 编号沿用 30 Hz，Up 为参考姿势抬头 16°。Cycles 同光，不模拟 UE 后处理。Before 和 After 均为本地重建。

```powershell
& $blender --background --factory-startup --offline-mode --disable-autoexec -t 6 --python-exit-code 1 $study --python "$d/face_proof.py" -- $compressed $newFolder
```
