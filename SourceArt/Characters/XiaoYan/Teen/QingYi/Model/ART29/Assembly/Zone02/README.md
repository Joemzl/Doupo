# 萧炎 · 少年期 · 青衣 | 分区复验 Zone02

第一章 1-3，PM-28 第四步。保留 cdb4572 [前版](../FaceP1/README.md)，仅供主美、TA 和制作人复审局部。B03b 仍用 cdb4572 造型，未接新排布。腰摆与手路不动。

[同光预览](Proof.png) · [空场可读 36 件](Portrait02.blend) · [真实面号交叠对](overlap.csv) · [异常面前后面积](faces.csv) · [分区结果](layout.json) · [角点](Zone02.npz) · [绳根接触](contact.json)

| 2048² 分区 | 面数 | 交叠大于 1 px² | 正面积交叠 | 面积小于 1 px² | 无像素中心覆盖 | 新包围框 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Portrait | 38548 | 748 → 0 | 1095 → 0 | 40 → 0 | 42 → 0 | 692 |
| Arms | 48409 | 182 → 0 | 406 → 0 | 175 → 0 | 185 → 0 | 2808 |

- 旧 UV 仅测三角面积、绕序与读回，漏测同岛折回。按物体和原网格零基面号逐对测，例 QY_Head_H35 的 58576 / 59772 由 7.00377 px² 到 0。全部候选用二维分离轴判正交叠，OpenCV 求面积。对连通面按交叠冲突分片，将微小和漏采样三角单列。两组最小面积均 >1.049 px²。每个包围框四周独立留 5 px，含留量的矩形无交叠、无越界。覆盖率 39.04% / 36.13%。零碎岛仍多，扩边空间已验，未声称 mip、切线或实际烘焙已过。
- 只按 _faces 里列出的三角读取 Zone02。UVMap 保持原样，分区外 Zone02 为零占位，禁全件直接烘。对象名键为左下原点像素坐标，_chart 为从 1 起的包围框号，_bounds 存 x0、y0、x1、y1。空场读回逐角与 NPZ 一致，Blink、八 Look 和两张内嵌源图保留。16 张 768² 图经 create-game-assets 检查。Base、Normal、Check、Lit 是无光、世界着色法线、分区棋盘和材质受光预览。
- [抬头](Up_Lit.png) 调下颌底弧、[耳下过渡](UpR_Lit.png) 和[戒绳根](Front_Lit.png)。绳头沿两侧伸入后领，绳下端与古戒未改。正面、±16° 俯仰和闭眼样本中双绳对颈、衣身、领、戒、头均零相交。尚有轻微下巴起伏、领内少量碎点，后颈两绳端未闭环，未验全程摆动和 UE。

复跑先运行 [排布](../../zone_repack.py) 再运行 [试样](../../face_zone02.py)。源参数同前版，两个新目录均须不存在。

```powershell
python -B "$d/zone_repack.py" $newLayout
& $blender --background --factory-startup --offline-mode --disable-autoexec -t 6 --python-exit-code 1 $study --python "$d/face_zone02.py" -- "$newLayout/Zone02.npz" $compressed $newProof
```

TA 如需独立比形，取同目录 face_wear.py 与 face_zone02.py。对未打 P1 的试身，只传一次 `study=runpy.run_path(str(source/'face_zone02.py'))['callbacks']()`，内部已含 P1，不叠加。fit_mesh 46271b23 在 7b34449 副本实合并 22 骨、156468 点、303066 三角、三槽，32 个 Study 键含双拳、眨眼及转视。此调用保持 UVMap，不装烘焙图集。待主美核本版后分通道试烘，并由 TA 复验 B03b 完整 39 键与正式接入。
