# 萧炎 · 少年期 · 青衣 | 后颈底色单图对照

## PM-28 已批准采用 CL05Nape

主美、TA、客户端与制作人已复查。TA-10 `fb9c708` 正式发布 74 包，相对[原试装 CL05 清单](../../../../Rig/TA10/UE/CL05.sha256)仅替换 `T_QY_05_Portrait_BaseColor.uasset`，其余 73 包不变。新包 SHA-256 为 `ba394ff338ab346abf4a0140ee6d6206dff2bd974d235de34acd6acf8b9b92f1`。

| TA 正式文件（LF） | SHA-256 |
| --- | --- |
| [发布清单 Release.sha256](../../../../Rig/TA10/UE/Release.sha256) | `9f9ef43ec41ad6a36c9fe824f52b22df9d6f357b35931ce1efff67c2b030d222` |
| [冷读回执 Release.json](../../../../Rig/TA10/UE/Release.json) | `5853c827dc7e30c86894edc947b6ff288f54ff0b0a7011519393a8894e3d2a97` |

**重建时只替换一张底色。** 保留 [Bake05](../Bake05/README.md) `f553785` 和原试装 CL05。[Bake05.blend](../Bake05/Bake05.blend) 内嵌的 Portrait 底色仍是旧图。重建 CL05Nape 时只将 Head 的 Portrait BaseColor 输入替换为 `2f80596` 的[定版底图](T_QY_05_Portrait_BaseColor.png)，沿用原材质、法线、ORM、角点色、UV 和绑定，不叠加内存试色。回退仍用 [Bake05 原底色](../Bake05/Maps/Portrait_BaseColor.png)。

[原版同光后颈与越肩照](../../../../Rig/TA10/UE/StudioCL05/README.md)用于修前对照。[主美与客户端同场复核](../../../../../../../../../Handoff/M1/Art/README.md#后颈定版--cl05nape)覆盖 Run、Turn、Six 共 22 对重点帧。主关首帧 Portrait 驻留 256²，原棕块核心 15 个像素中仍达到旧阈值的为 0。转身和近距抽帧未见原棕块或新增成片亮边。此结论限于所验机位与帧，128² 发际混色仍需留意。

## 历史记录 · 定版前单图试导

以下为 `2f80596` 交件时的记录，发布状态以上方定版说明为准。

PM-28，第一章 1-3。基于 ART-29 [Bake05](../Bake05/README.md) f553785 和 [UV05](../UV05/README.md) b0921be。沿用 ART-27 与工坊原件。采用 TA-10 Nape/Atlas 已交候选，角色岗校验并归档。**仅交 TA 在副本试导一个底色包**，由主美和制作人复核，未替换 CL05。原图、内嵌库和其余 73 包保留。

[唯一候选](T_QY_05_Portrait_BaseColor.png) · [面与岛编号](T_QY_05_Portrait_BaseColor.json) · [逐面改动数](Check/delta.json) · [同光与采样复算](Check/trial.json)

- 原图 SHA-256 `885633ae543fe442abc73bd7397d0eebcb430f2d65755b1a1f7f9d3981a0cfb1`。
- 候选 SHA-256 `1ff8d5be3efb0a0bc3dd2da7d38eab4b2f4040cc5c768e75daf204c988298f10`。使用 2048² RGB sRGB 底色，沿用 CL05 的压缩和流送。不要叠加 TA 的内存材质试色。回退直接取 [原图](../Bake05/Maps/Portrait_BaseColor.png)。
- 唯一着色依据为 TA-10 的 [nape05.py](nape05.py)，与交件脚本原字节一致。按未蒙皮的毫米位置和线性暖色限制后颈范围，线性目标 (0.944, 0.613, 0.393)，最大混合权重 0.946，发际渐暗上限 10.5%。原色取量化过的 Bake05。保留法线、ORM、角点色、材质、形体、UV、22 骨和 39 键。

## 技术复核

独立读取 Bake05.blend 的 239310 个头部面角。按原三角和 Atlas05 重心回算颜色，重建 Portrait 全部 1787697 个实际采图核心及其扩边。核对原图、候选全部 4194304 个像素，量化后逐通道差为零。create-game-assets 的 asset_report 核过尺寸与 RGB。

- 核心改动 4754 个，仅 QY_Head_H35 的 Slot_Head，249 个零基面、6 岛。面 38287 在内，共边外侧 Detail 面 43566 不变。扩边改动 3091 个，总改动 7845 个。所有扩边归属与 Bake05 一致，其他有效核心变化为零。两处灰蓝过渡点在面 45690 与 45901，最大通道差分别 2、9。见 delta.json 的 edge，贴图坐标从左上零基算。
- TA 原版 StudioCL05 与内存试色 Trial 的八机位、摘要、动作和灯组已核对。背面同区 Head 637 点中位 RGB 从 162/96/55 到 209/184/158，Detail 419 点保持 209/185/159。横向亮度差 P95 从 13.38 到 4.86。越肩及正背面的棕色边界减轻，领缘上方仍有小暗点。此为 TA 内存材质原照，候选贴图尚待 UE 同框。
- 将同一批 637 个点映到原图，比较先滤波再按位置试色与先做单图再滤波。2K 时二者底色中位均为 245/202/165，单点最大通道偏差 P95 为 0.456 字节。模拟线性盒滤及双线性采样，256² 和 128² 下 P95 为 8.426、15.608 字节，超过 8 的点数为 38、121。过滤顺序会影响边缘，以上不含 UE 压缩。主关首屏实测曾为 256²，须复看发际、领缘、右肩后方、转头和抬颈。未验完整动态和性能。

## 复查命令

在 ART-29 树根用 PowerShell。S 为独立临时目录，check 为尚不存在的子目录。TA 交接样本参数可省略，省略时只复核单图及 UV。verify.py 仅读候选并写核验报告。需 Blender 5.3、Python、NumPy、SciPy 与 OpenCV。

```powershell
$A = (Resolve-Path 'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly').Path
$N = "$A/Nape"
$S = (New-Item -ItemType Directory "Saved/ART29/Nape-$([guid]::NewGuid())").FullName
& 'D:/Softwares/blender/blender.exe' --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --python "$N/corners.py" -- "$A/Bake05/Bake05.blend" "$A/UV05/Layout.npz" "$S/head.npy"
python -B "$N/verify.py" "$S/head.npy" "$S/check" '../TA-10/Saved/TA10/Nape'
```

需要从原图重建时，在同一临时目录执行以下命令。输出不写入源目录。

```powershell
python -B "$N/nape05.py" "$A/UV05/Layout.npz" "$A/UV05/Slots.npz" "$S/head.npy" "$A/Bake05/Maps/Portrait_BaseColor.png" "$S/T_QY_05_Portrait_BaseColor.png"
```
