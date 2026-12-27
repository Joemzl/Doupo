# 萧炎 · 少年期 · 青衣 | 颈袖腰带合样 Bake03

第一章 1-3，PM-28。依据 ART-27、工坊头身、[Body04](../Body04/README.md) 锁形和 [Bake02](../Bake02/README.md)。**只交主美和 TA 独立试导**。不改正式模型，未做全身烘焙。正式 UV04 将另用完整两张图，勿混用本次试样的分区坐标与正式图集坐标。

[同光九机位](Proof/Preview.png) · [局部变化](Proof/Details.png) · [两区 MIP](layout.json) · [指定三处](Proof/blocks.json) · [误差](Proof/ranges.json) · [材质摘要](maps.sha256)

## TA 单次接入

- [LocalBake.blend](LocalBake.blend) SHA-256 `e229dda1c30f2aa29375730257479490482cb2b6d317cd21fb5679116b744240`。在 Body04 试导副本套用，沿用 wear_bake 的拷贝网格、按名称还原权重和驱动步骤。38 件，38,548 面 Portrait 和 59,337 面 Arms，后者含腰封 2,983、左带尾 7,945。16 件有分区。QY_Tail_L 取装配完的 B03f 全键，不能再加 6 mm。已含 P1、下颌和绳根调整，勿再次调用。保留 Boot04 与后摆 Seam04，后摆不在本库内。
- [Zone03.npz](Zone03.npz) SHA-256 `f43a8478ddff3280c6baf1084436179cb36a8bccfd5684517c79a628a5eed80d`。图层与试样材质沿用 Zone02、Portrait_Zone02、Arms_Zone02 命名以便复用工具。按各件 `_faces` 零基面号，以物体名键中 2048 左下像素格除以 2048 写入 UV0。仅这些面占用局部测试槽。首选直接保留此库分裂法线，按第一个 UV 通道重算 MikkTSpace 并逐角比。其余面继续用原 UVMap。禁在锁形源上统一重建法线。检查表和签名、件数、三角数均按本批另设。
- 仅用六张无后缀 2K BaseColor、Normal 和 ORM，贴图库内嵌与 PNG 原字节相同。BaseColor 为 sRGB，未乘 AO。Normal 为线性 +Y，UE 仅翻绿一次。ORM 线性 R 遮蔽、G 粗糙度、B 非金属，勿另乘 AO。其余为检查图。头部冷色趋 205°，饱和度乘 0.8，粗糙度 0.61–0.66。暖肤保持原底色，粗糙度 0.68。青衣主色 188°–195°，粗糙度 0.80–0.86。金色束带 0.69。未改瞳光与场景曝光。TA 负责瞳光、暖暗部和背面响应。
- 腰带和带尾采用工坊 UV、翻边重展与真实几何自遮蔽，约 1.34 倍原 UV 线密度。390 退化翻边已重排。尾带 19 个面角平均法线反向，逐角与几何面法线核对后为零。受光[背面](Proof/Rear_Bake.png)仍明显暗于[正面](Proof/Belt_Bake.png)，同灯[底色](Proof/Rear_BaseColor.png)保留金黄和白纹。应由 TA 按真实月光复核，禁整条强提亮。

## 原色、法线与缩小

1. 保护原眼型和耳下过渡。只在颏底内侧平滑减弱贴图法线偏移并让网格分裂法线逐渐回到源着色方向，局部自遮蔽减弱至原差额的 18%。无形体改动或烘入的阴影。TA 报原 Down2 灰带 AO=1 无变化、平法线差 0.57，仍需用 Sync04 实际 NeckProbe 0.75 核。此处 Down2 为 Blender -38° 低头 16° 的本地近似，NormalBefore/After 表示网格着色方向，Normal 表示切线编码。Half 取本地 0.5，UE 验收只认 Sync04。
2. 先按原岛实际覆盖和三角边线留 5 或 8 px 再以 8 或 16 格对齐。大色差面尽量分角落排。旧分区按整数像素搬移，未降密度。主美指定左上坐标 (496,264)、(944,504)、(792,544) 三个 8 格块的衣装标签数由 3、2、2 降到各对应新块均 1。按分区三角检查，97,885 面无正交叠、无反向、无漏中心，面积均 >1.049 px²。带尾和腰封额外独占 202,553 个核心像素。waist.json 的 texels 按三角计命中，含共边中心。
3. 计算全 12 级至 1²，底色在线性域过滤、法线重归一。2K 至 256² 核心像素异岛混入及双线性压力偏差 >1% 均为 0。128² 时面颈 10 个、肩袖腰带 126,046 个超过 1%，后者 53,746 个超过 10%。压力色会放大同材质间串色，实际 128² 暗边和亮点仍要看 UE，不能声称通过。不得禁用 MIP。实导核 BC5、DXT1、真实流送、右闪、低头、背面和白边。未做常规关卡验收。

## 复跑

在 ART-29 本树准备 body_stage.py 的私有副本，Blender 5.3 后台工厂、离线、禁自动执行。以下传绝对路径，$d 指本目录上两级，$w 指新的本树临时目录，$compressed 是 [Wear](../PreflightB/Wear.md) 的动作缓存。前两次 Blender 从空场调用，belt_preview 从本树 Saved/ART29/F4/TA-10 启动。Python 需要 NumPy、SciPy、OpenCV。

```powershell
& $blender @blOpts --python "$d/belt_geo.py" -- extract "$w/extract"
python -B "$d/belt_uv.py" "$w/extract" "$w/sash"
& $blender @blOpts --python "$d/belt_geo.py" -- prepare "$w/sash"
python -B "$d/belt_pack.py" "$w/sash" "$w/Bake03"
& $blender @blOpts --python "$d/belt_preview.py" -- "$w/Bake03/Maps" $compressed "$w/Bake03/Proof"
Copy-Item "$w/Bake03/Proof/LocalBake.blend" "$w/Bake03"
python -B "$d/belt_audit.py" "$w/Bake03/Maps" "$w/Bake03/Proof" "$w/audit"
& $blender @blOpts --python "$d/belt_read.py" -- "$d/Assembly/FaceP1" "$w/Bake03"
```

交付的库与非腰部预览先行生成，腰带近景补用 --waist 单独复拍，带手、锁定后摆弧度与 28° 视场。两次同一组贴图和分区。create-game-assets 实检 78 张 768² 预览。
