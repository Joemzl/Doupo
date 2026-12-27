# 萧炎 · 少年期 · 青衣 | CL05Nape 定版照

第一章 1-3，PM-28。正式资产提交 [fb9c708](../Release.json)，UE 5.8.4。主美可直接链接本目录原图。25 张离屏棚拍与主关玩家镜头分开使用，沿用 [CL05 原版](../StudioCL05/README.md) 同机位、白光、手动曝光和 Idle 第 0 秒。图中未做遮挡修图或后期调色。

## 独立越肩

![CL05Nape 右肩后方 1920×1080 固定棚拍](OverShoulder_R.png)

[原版越肩](../StudioCL05/OverShoulder_R.png) · [定版越肩](OverShoulder_R.png) · [原版后颈](../StudioCL05/Head_Rear.png) · [定版后颈](Head_Rear.png)

## 同光原图

| 角度 | 近脸 | 全身 | 眨眼 |
| --- | --- | --- | --- |
| 正面 | [正面](Head_Front.png) | [全身](Body_Front.png) | [半闭](Half_Front.png) · [闭眼](Closed_Front.png) · [复开](Reopen_Front.png) |
| 人物左 38° | [左前](Head_P38.png) | [全身](Body_P38.png) | [半闭](Half_P38.png) · [闭眼](Closed_P38.png) · [复开](Reopen_P38.png) |
| 人物右 38° | [右前](Head_N38.png) | [全身](Body_N38.png) | [半闭](Half_N38.png) · [闭眼](Closed_N38.png) · [复开](Reopen_N38.png) |
| 人物左 90° | [左侧](Head_P90.png) | [全身](Body_P90.png) | |
| 人物右 90° | [右侧](Head_N90.png) | [全身](Body_N90.png) | |
| 背面 | [后发与领](Head_Rear.png) | [全身](Body_Rear.png) | |

双手见 [张手](Grip_Open.png)、[半握](Grip_Half.png)、[满拳](Grip_Fist.png)。[核验清单](index.json) 含逐张 SHA-256、机位、灯光、形态实值、同框差异及使用的 12 件发布依赖。固定照采用全驻留。实际 MIP 以主关日志为准。

## 变更与交接

- 原版 [Release.json](../History/CL05/Release.json) 和 [Release.sha256](../History/CL05/Release.sha256) 保持 ad0e11c 字节。正式版 [Release.json](../Release.json) 和 [Release.sha256](../Release.sha256) 为 fb9c70867a9cb1ece94cc55c438b564a07937257。回退时使用原版底色包与两份历史回执配套，不能混用。
- ART-29 的 UV05 b0921be、Bake05 f553785 为基础。仅用 2f8059691751270885364289a7c730fa8d2e6126 的 `SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Nape/T_QY_05_Portrait_BaseColor.png` 覆盖旧图，源 SHA-256 为 `1ff8d5be3efb0a0bc3dd2da7d38eab4b2f4040cc5c768e75daf204c988298f10`。勿从原内嵌图覆盖修订或叠加试色材质。
- 唯一换包为 `Content/Doupo/Characters/XiaoYan/Teen/QingYi/T_QY_05_Portrait_BaseColor.uasset`，SHA-256 为 `ba394ff338ab346abf4a0140ee6d6206dff2bd974d235de34acd6acf8b9b92f1`。另 73 包沿用原版。双 2K 三槽不变。发布总计 69548774 字节，Git LFS 与实物校验一致。
- 导入保留 sRGB、TC_Default、Character、组内生成 MIP 和正常流送。Head 的底色图与 Detail 的肤色在后颈交界处出现棕块。依据原 UV 三角与参考姿势暖色范围修订 249 个面、6 个岛的 4754 个采样点及 3091 个扩边点。原图集其余采样点不变。未改法线、ORM、模型、槽、材质、骨架、动作或灯光。
- UE 单包重开和空工程 74 包冷读均零错误零警告。22 骨、39 形态、63 序列、2393 个采样键、3087 时刻，峰值 0.08458 cm。唯一数值差为原动画 DodgeBackSettle 的最大缩放误差由 6.3181×10⁻⁶ 变成 7.3910×10⁻⁶，按实际回读记录。TA-10 本地 `Saved/TA10/Nape/Cold/cold.json` 对应 readback_sha。TA 自检用 `python Tools/TechArt/TA10/release05.py`，只读默认模式。成品构建与性能由 QA、客户端另验。

| LF 原件 | MD5 | SHA-256 |
| --- | --- | --- |
| Release.json | 4f558856f65c73000e10dca91127689f | 5853c827dc7e30c86894edc947b6ff288f54ff0b0a7011519393a8894e3d2a97 |
| Release.sha256 | cf789825888d33094e35517771631bd1 | 9f9ef43ec41ad6a36c9fe824f52b22df9d6f357b35931ce1efff67c2b030d222 |

## 实拍结果与边界

背面近照中，原中央与侧颈的中位色为 162/96/55 与 209/185/159，修订后为 209/184/158 与 209/185/159。正面和 ±38° 的近脸每通道最大差 1。三个角度复开相对同版睁眼的明显变化像素均为 0。白领上沿原有小暗点仍在。极近景强制 256² 时发梢混色轻微，128² 时更明显。

客户端 `Saved/W/CL-12/Saved/CL12/Neck05/` 的 Run 93ac846b、Turn 4d7eb922、Six 35a26576 与 Bake05B 的 133 对原帧采样字段相同，主审 22 对最近一次驻留一致。Run 和 Turn 的头部色图实测始终为 256²，Six 记录 256²、512² 和 1024²。首屏、侧转和扭身抽帧可见后颈棕块减轻，未见新增成片亮边。上述为选版时同包对照，不代替正式入口的连续原速和性能验收。
