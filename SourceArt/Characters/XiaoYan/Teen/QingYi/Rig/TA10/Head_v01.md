# ART-28 Head_v01 · 萧炎 · 少年期 · 青衣 · PM-24 首件复核

**未发现阻断整角粗模的技术问题。** 建议继续用同一工具、ART-27 的 Full 四向图试整身比例与分件。首件可作头部轮廓、材质方向和刚性头骨对位参考。眼、脸、发、颈连成一体，不能直接交表情或正式蒙皮。是否放行生成归制作人。本次没有进入工坊、联网、发任务或判断扣费。

- 只读 ART-28 的 Model/ART28/Head_v01/Received。原件及 TA 临时副本 SHA-256 均为 `5d6b25463af93828fc2fefe2e3af64d5722064eaa321debd6b197f66c25e8516`。Received/Views 四张输入已齐，manifest.json 可用 magiclomix-modeling 的 check_tripo.py --local 离线复核，实测退出 0、views=4。仅项目内部审查。回执、复用和结算不在离线核验范围。
- Blender 5.3.0 空场单网格读回，46,521 顶点，79,770 三角形，零面积面 0。12,864 条单面索引边均能在精确相同端点找到反向边，6,432 对全部存在 UV 差异。按 XYZ 精确相等归组后 39,883 个位置，119,655 条边均邻接两面，绕序冲突 0，连通块 1。未发现真实开口。没有焊接原件，也未凭闭合性排除自交或内部薄壁。
- 原始面朝 Blender +X、上 +Z。转入 QY_01 前绕 Z −90° 至面向 −Y，禁镜像。导出时再按已发协议转轴。单材质、单 UV，内嵌 2048² Color、ORM、NormalGL。眼睑、眼球、发束和颈部需另拆并重拓扑。

## 实测配准和活动范围

2026-12-27。主美 ART-27 `65a8a89` 的 Head 与 Received/Views 四张图逐端口 SHA-256 一致。对照该版 Head 四向、Full 的领线与青衣 v01 近景。Blender 5.3.0 正交 600²、视宽 1.12 m，CPU 自发光显示原色贴图，仅诊断。原始 +90° 为正、−90° 为背，180° 为人物左侧、0° 为右侧，128° 和 52° 分别从人物左、右偏 38°。耳前挑束、偏分刘海、顶翘没有左右反转。实物 [复测数据](Head_v01.json) 与 [复测脚本](../../../../../../../Tools/TechArt/TA10/head_check.py) 同交。

| 项目 | 实测与限制 | 整角和精修要求 |
| --- | --- | --- |
| 尺度 | 原包围盒 XYZ 约 0.948 / 0.981 / 0.963 m。以发尖至颏底约 0.914 m 对齐 27.2 cm，等比乘 0.297671。包含颈根全件高 28.679 cm，切面底 Z 145.32 cm | 换算按含发尖 174 cm 的工作比例，切面中心 XY 先对 head，颏底 146.8 cm。不能将含颈高度当头高，也不能给骨架缩放 |
| 眼耳 | 正面虹膜中心约 y=360 px，换算眼线 156.33 cm，较图约 +0.43。侧耳约 y=325–438 px，Z 158.27–151.99 cm，落在建议耳端误差内。手读约 ±3 px，非球心 | 右侧 38° 远眼只余窄条，左侧 38° 也遮挡部分，弱于 v01 斜面。保留眉压眼、蓝瞳与尖下颌，先挪主束内侧和眉前小束，补远眼露出。眼白、虹膜、瞳孔、睑缘与睫毛必须分区。无独立眼球和表情键，不能直接做眨眼、转视 |
| 后发与颏 | 背面大轮廓和耳后分束可留。颏尖与颈底仅差约 1.48 cm，窄颈闭底。后发末端样点 Z 146.01 cm，低于 Full 领上沿 148.2 cm，抬头 20° 降至 144.69 cm。低头 20° 颏底降至 144.38 cm | 这些是高度重叠风险，未带衣领测穿插。拆后发、发根与立领，按全身背面重审可见末束。保留下颌内侧、耳后和颈胸厚度，去掉颈部封底，留环线搭接 neck 与上胸 |
| 活动 | 临时在内存中全点权重 1 跟随 head。左右 45°、抬低 20° 和两组组合姿势，逐点对刚体理论变换最大差小于 0.001 mm，复位正常。359 个颈底取样点最大位移为侧转 3.09 cm、组合 5.16 cm | 仅支持整头刚性预览。闭底不能跟随头骨直接拼身体，颈根需逐步过渡至 neck、spine_02，发领与皮肤分开。未验颈部软权重、眼睑闭合、角色动作或 UE |
| 材质 | 单 UV 单材质。Color 为 sRGB JPEG，深色眉线、嘴线、眼高光和发亮面保留在色图。ORM 为非颜色 JPEG，GLB 只接 metallicRoughnessTexture，无单独 occlusionTexture 声明。NormalGL 为非颜色 PNG | 不凭 ORM 文件名推定 AO 已生效。精修需检查发束边与眼口线的烘焙阴影，切线与法线绿通道只转换一次。重新 UV 时先保留旧缝用于投射，不在原件直接按距离焊接 |

## 复跑

在 TA-10 根运行，使用首轮文档中的离线 Blender 参数。脚本只接受已核准 SHA-256。预览为本树 Saved 中的临时诊断图，无网格、贴图或绑定副本入库。

```powershell
$q = 'SourceArt/Characters/XiaoYan/Teen/QingYi'
$src = "../ART-28/$q/Model/ART28/Head_v01/Received"
python -I -B -X utf8 .agents/skills/magiclomix-modeling/scripts/check_tripo.py "$src/manifest.json" --local
if ($LASTEXITCODE) { throw '归档校验失败' }
$expected = '5d6b25463af93828fc2fefe2e3af64d5722064eaa321debd6b197f66c25e8516'
if ((Get-FileHash "$src/original.glb").Hash -ne $expected) { throw '摘要不符' }
New-Item -ItemType Directory -Force -Path Saved/TA10/Head | Out-Null
if (!(Test-Path Saved/TA10/Head/original.glb)) { Copy-Item "$src/original.glb" Saved/TA10/Head/ }
& blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --threads 4 -P Tools/TechArt/TA10/head_check.py -- --views
```

TA 已释放复核记录。主美接远眼与发领复核，ART-28 接整身比例、分件和精修，制作人决定后续工坊范围。
