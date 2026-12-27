# 萧炎 · 少年期 · 青衣 | Wear2 P1 前摆替换试件

第一章 1-3。角色美术交 TA-10、制作人和主美。仅限 307af89 试穿副本 A/B；无成品网格、腕路或新增驱动。[前跑](Run.png) · [侧衩](Slit.png) · [逐帧明细](frames.json) · [右臂交叉测](run.json)

## 给 TA 的最短接件

复制 [Front.npz](Front.npz) 和 [hem_right.py](../../hem_right.py)。SHA-256 分别为 `79d406875a452ee6d29691a57e65666f66b8f1d8ee8c981dc6f487b460513259`、`342293d56a66e534f6505c778274d91317ba9ec366c8d69c4ecf53323f900189`。在 307af89 的独立 63 件试穿副本，按 TA 的 wear_seam.py e9d9fbf9 先 patch("soft") 再 patch("relief") 各一次。保留裤、尾的公共调整。**以下一次替换前摆，不能再调 wear_p1.change、adjust 或另叠 Spread_R。** 若已有 TA 版，另从同基线复制一份。

```python
import bpy, runpy
mod = runpy.run_path(str(copy_dir / "hem_right.py"))
mod["replace_trial"](bpy.data.objects["QY_FrontFlap"], copy_dir / "Front.npz")
bpy.context.view_layer.update()
```

- 仅替换 QY_FrontFlap 的 Lift20_R 至 Lift100_R 五档和 Spread_R。NPZ 是整键局部坐标米制 float32，已含该前摆的 relief 量，按 Basis 与面环顺序验证 7205 点，重复应用等值。保留 HemDrop、HemFold、Pass_L、左侧抬腿、内衬和后摆。原后摆与左补边没有额外弯折。f678 两条相交白边射线都命中同一前摆，如面 1640、5850、111；另压后摆会影响没出问题的侧面。回退重开 307af89。
- 收回原来近竖直的中缝，右髋中段回落，贴大腿上缘留折量，右外展稍收衩角。腰口参考 Z≥1043 mm 的点不叠角色岗修形。UV、拓扑、骨架、动作和 39 键协议不变。

## 结果和限制

A 为 307af89。B 用上述 TA soft、relief 和角色替换件，仍沿用已发布的左 18°、原右臂。C 为 B 加 TA 右臂临时 16° 的预演，仅用于区分右手遮挡。原机位取 Full.log 的摄像机位置及角色朝向后重新对准髋部，384² 同光近景。16 个零基样点对齐原片髋、胸、两脚、双腕，试调右臂前最大坐标差 0.011 mm 以内。非 UE 重拍。

- f72–74 高抬的白边不再高挂至腹前，f75–79 随膝下落。f72 顶部还有短折角，f12–14 右内侧仍偏暗。f677–679 贴身后仍有短白条在视线上相接，需同机位看连帧。B 的前摆对右裤 f12/13/14 为 49/52/0，f677/678/679 为 15/0/0。f13 对左裤 48、对后摆 79，不能据局部视角宣称内层无交。frames.json 的 contacts 依次是前摆对右裤、左裤、左补边、后摆。
- A 的右掌指在 f73–80 触前摆，B 在 f75–80 仍触前摆；f74 从 696 对到 0。此前 307af89 的 157 + 657 只验左手。新试验加测左右掌和各五指对十件及左右袖口、前臂对前摆。18° 左轨始终保留，**右侧试算与左侧角度分开**。TA 的右臂预演函数 376ad40a 按 120 Hz 逐点扫一轮 0.6 s 前跑。B 的右侧 0/8/10/12/14/16/18/22/26° 各档有掌指交的采样数分别 24/17/1/0/0/0/0/0/0，袖口与前臂为 0。供 TA 先验右侧 12–16°，不得当作新动作提交或覆盖已发布动作。未验该组合起停、混合、压缩和 UE。
- 本批仅测试衣片，右臂轨迹由动作岗和 TA 决定。如 TA 单独形态已能达到相同剪影和手部余量，本试件不并入。

[复核脚本](../../hem_right_test.py) 沿 [试穿说明](../PreflightB/Wear.md) 的独立输入文件夹，另放 CL-12 Wear2 的 Full.log 和 TA 在制 wear_seam.py、wear_p1.py（后者本机副本名 trial.py）。锁定当次文件内容，TA 后续脚本不同请勿混测。角色工作树 Saved/ART29/P1 留有当次副本。Blender 5.3 后台以离线禁自动执行方式打开 7b34449 的试身副本后传 `--python "$d/hem_right_test.py" -- $inputs $fresh`。复跑的 Front.npz 摘要两次一致，45 张 PNG 经 create-game-assets 图像工具检查，拼版保留用于复核。
