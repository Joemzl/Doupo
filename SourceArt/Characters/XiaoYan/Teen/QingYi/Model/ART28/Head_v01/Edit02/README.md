# ART-28 · 萧炎 · 少年期 · 青衣 · 第二版眼区

第一章第一关 1-3。交制作人、主美、TA-10、ART-29。仅项目内部试绑。[HeadStudy.blend](HeadStudy.blend) 的 SHA-256 为 `1b245a9ed2a44ad6499d72e1cba1842ed1aa1b37120c4b851263087c05cfea9c`。独立保留[上版](../Edit/README.md)与[工坊原件](../Received/original.glb)。

- 896² 人物左 90°，从左上起算第 (241,546) 像素中心。旧版 1d68f83 实测命中 Sclera_L。旧版三角度闭眼检查不覆盖侧面。新加 OrbitalWall_L/R 与睑缘在眼球外周重叠包覆，重开新源同点命中 OrbitalWall_L。保留完整双眼和 Gaze_L/R 转动。稍收窄睑裂，清理眉尾，减轻鼻翼阴影，嘴角微抬，下颌与眼心基准不变。
- [完整扫描](visibility.json)按状态、眼侧、相对该眼方向角记录可见像素数及八邻域各连通区像素。每只眼独立渲射线，排除脸、头发、眉毛和另一只眼。每个视角取 190×156 眼区，采样步长 0.326/896 米。正面和双侧 38、60、75、90°，共 9 角。正视、水平 ±15°、竖直 ±10°、半闭、闭合、两组极限斜视闭合、复开共 10 状态，双眼 180 组。多余孤立区 0 组，闭眼漏白 0 组。人物左眼同侧 90° 正视可见 1707、半闭 819、闭合 0 像素，复开正面像素与初始一致。未覆盖所有插值、头动与引擎变形。
- [自检摘要](audit.json) · [六向](Views.png) · [转视与闭眼](Motion.png) · [两侧斜角](Sweep.png)。27 张图 896² 与三张拼版通过 create-game-assets 检查。侧面仍有眼眶过渡线，鬓角和眉尾需要主美复核。骨架、游戏材质、绑后遮挡未验。

![外眦八角度](Sweep.png)
![极限转视、半闭、闭眼与复开](Motion.png)

保持原资产目录结构，从 ART-28 工作树根执行，目标须为新目录。

~~~powershell
$d='SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28'
& 'D:/Softwares/blender/blender.exe' --background --factory-startup --offline-mode -t 6 --python-exit-code 1 --python "$d/refine02.py" -- "$d/Head_v01/Received" Saved/ART28/EyeRepeat
~~~
