# 萧炎 · 少年期 · 青衣 | Bake05 整身烘焙

PM-28 第一章 1-3，角色岗交主美与 TA 独立试导。按 ART-27 核定的青衣和两件工坊源，经 [Body04](../Body04/README.md) 与 [UV05](../UV05/README.md) b0921be。只读接件，待实机复核。未改 UE 包、绑定或场景。

[可编辑源](Bake05.blend) · [三槽面号](../UV05/Slots.npz) · [逐角颜色](FitColor.npz) · [摘要](maps.sha256) · [空场检查](Check/load.json) · [逐件取色](sources.json) · [分区与缩小](bake.json) · [颈区](neck.json)

## TA 接件

1. 在试导副本复用 UV05 绑定与逐件映射。新库 ART29_Bake05 仅 63 个未绑定件，155148 点、300426 三角、39 个非 Basis 键。保留 QY_01 的 22 骨，右衩和靴口已含。Jaw03、P1、带根均在源内，禁止重叠。空场按 Body04 比较基形、角序与键，法线与 UV05 帧差为零，898638 角的切线最大向量误差 0.00000211 以内，副切线符号一致。源 SHA-256 为 `a737080005dde19c9d0ef04a88374634dce47403f0dca74bbeb21e040d48b143`。
2. 直接使用 UV05 的 Atlas05 为唯一 UV0 和切线基，保留分裂法线。原 UVMap 只溯源。按 Slots.npz 的零基多边形号，顺序 Slot_Head 对 Portrait、Slot_Cloth 对 Arms、Slot_Detail 对逐角色，分别 94321、151607、54498 三角。勿在源上统一重算法线。FitColor.npz 按物体名给全部角 RGBA uint8，同库内 BYTE_COLOR 的 color_srgb。沿原 Wear 读字节当线性值除以 255。Blender 观察层 UEPreview 为相同的线性值。仅 Detail 读该色，不再按漫反射或 P1 生成。耳眼周、颈、手指与纹理槽按面索引，勿按物体整体切槽。
3. [Maps](Maps) 仅加载 Portrait 和 Arms 各一组 2048² BaseColor、Normal、ORM。内嵌六图逐字节一致。底色 sRGB，Normal 为线性 +Y，进 UE 仅翻绿一次。ORM 线性 R 遮蔽、G 粗糙度、B 非金属。单独 AO 图为核验用，勿重复相乘。保留流送和全级 MIP。素材响应、暗部补暖、瞳光和金带背面交 TA。勿烘补光、统一抬亮或重调曝光。

## 来源及待验

- 从锁定的原纹理 UV 按同面重心采样，补色与眼区使用 Bake03 的 UEPreview 逐角值。仅取颜色，未套旧库坐标和法线。腕掌接边目标线性字节 245/156/103，前臂在 930–954 mm 渐回原图，指尖逐渐转暖。全头冷色向 205°、饱和度乘 0.8，粗糙度 0.61–0.66。皮肤 0.68。青衣主冷色 188°–195°、粗糙度 0.80–0.86，白边保留。金带保原图及暗面，粗糙度 0.69。
- AO 按单件局部 24 射线、12 mm 半径，头部分离发肤，排除旧绳印，独立于底色。切线图仅回填现有几何的局部发束及布褶，硬折与脸颈保留锁定法线，未投射其他网格。无新增高模。用分区扩边，纯 Detail 图岛不采图，可为邻近真实采图面提供扩边。未移动 UV。bake.json 按左下原点记录各级 RGB 数组摘要，按输出行顺序计算。128²、256² 另有以实际同岛颜色为基准的最大 sRGB 通道差，over8 指大于 8 字节的采样核心数，不等同于二色压力偏差。无采样的 Detail 不计入。
- TA d23d54a 低头右颈 P2。QY_Tunic 12409 背面在 Detail，折算底色约 250/207/169，不采 Arms。QY_Neck 2301、2304 各六个核心点在 128² 盒滤及 sRGB 双线性抽查分别为 254/210/173、253/209/172。两面各有 2、3 个角的分裂法线与几何面点积为负，邻边同点法线连续。未见底色变黑。保留锁形和现有法线，TA 继续核低头折面与双面受光。未认定黑线消失。
- 需实导对照首屏 128²、稳定 256²、低头和抬头、眼睑半闭与闭合、耳下、腕掌、右衩、后带和完整动作。压缩后采样、运行时阴影及低级 MIP 尚未过实机验收。

## 本地复算

本工作树根目录，D 指 Model/ART29，S 指独立空的 Saved/ART29 子目录。Blender 5.3 使用后台、工厂设置、离线且禁自动执行。Python 用 numpy、scipy、opencv。S/h1、S/maps、S/maps/Check 由脚本新建。发布排除 _m3 和 _m4 的验证图。

```powershell
& $blender @blOpts --disable-autoexec --python "$D/hero_source.py" -- "$S/h1"
python "$D/hero_maps.py" "$S/h1" "$S/maps"
python "$D/hero_neck.py" "$S/maps"
& $blender @blOpts --disable-autoexec --python "$D/hero_material.py" -- "$S/maps"
& $blender @blOpts --disable-autoexec --python "$D/hero_check.py" -- "$S/maps" "$S/maps/Check"
```
