# 萧炎 · 少年期 · 青衣 | Bake02 局部实烘

第一章 1-3，PM-28 第四步。依据 ART-27 65a8a89、ART-28 fbd4881、ART-29 603bb1d 工坊整身与 [Zone02](../Zone02/README.md) 4df23ca。**可交主美审近景、TA 独立试导。缩小串色未过，勿替换整身。**

[局部同光对照](Proof/Details.png) · [27 张原机位总览](Proof/Proof.png) · [面颈棋盘](../Zone02/Front_Check.png) · [肩袖棋盘](../Zone02/Arm_Check.png) · [空场模型](LocalBake.blend) · [贴图指标](Maps/bake.json) · [实图与双线性复验](Proof/ranges.json)

## 接入范围

- LocalBake.blend 的 SHA-256 为 `a910432d9e09ac98b7a413c761427a6d5fa296d170c59f6a995765725212921e`。空场追加 ART29_Bake，36 件，含 Blink、八路 Look，无骨架与动作。已含 P1 和 Zone02 修形各一次。**不可在已打 P1 的 B03f 再调用修形**。两原图和六张新图已内嵌，逐字节核了六张新图。原始 UVMap 保留。
- 只在 [Zone02.npz](../Zone02/Zone02.npz) 的各物体 `_faces` 内应用，见[零基面表](../Zone02/faces.csv)。Portrait 38,548 三角、Arms 48,409 三角，核心各 1,637,997 / 1,516,226 像素。逐面材质槽和逐角 Zone02 UV 已回读匹配。分区以外 UV 为占位。先用局部拷贝试导，取同名分区的三角、目标分裂法线与对应 Zone02 切线。建议在试导拷贝把 Zone02 放首通道后按其生成 MikkTSpace，避免 UE 用旧 UVMap 求切线。旧三槽合并流程不能直接保留这两个试验槽。
- Maps 目录每区只取无后缀的 BaseColor、Normal、ORM 三张 2048² PNG。底色 sRGB，Normal 线性切线 +Y，UE 按 DirectX 约定仅翻一次绿。ORM 线性，R 接遮蔽，G 粗糙度 199/255，B 非金属 0。AO 单图与 R 完全相同。Blender 同光图以 40% 强度预览遮蔽，贴图底色未乘 AO。Coverage、Chart、Stress 和各级缩小图仅用于诊断。
- 逐原三角重心插值从工坊原图线性双线性采样或读 UEPreview。各件各自计算 12 mm 内自遮蔽，法线起点偏移 0.36 mm，每有效顶点 24 条余弦半球射线。头发和皮肤按原色分组，衣领按槽分组，颈与头独立，戒和绳不参与。原模型胸前残留压痕区域平滑减去自遮蔽，避免重印戒形。脸颈和肩袖分别保留 32% 和 61% 遮蔽。
- 法线来自同拓扑着色法线转移。目标在连续处混入 28% 几何顶点法线，保留硬折。右卷袖 QY_Cuff_R 原面 793 的角 1（loop 2380）切线退化，目标法线向面法线调 18% 后重算。空场再算分区全部切线，长度偏差 <0.001。8 位法线编解码角误差 P99 均 0.319°，最大 0.321° / 0.346° 以内。未计 UE 压缩。勿将此图直接套原 P1 法线。

## 目检与缩小风险

- 同光 Source / Bake 各五机位，另出无光底色、切线图、AO 及[正面绳戒遮罩](Proof/Front_CordMask.png)和[耳侧遮罩](Proof/UpR_CordMask.png)。红戒、绿人物右绳、蓝人物左绳。抬头颏底 x350–420 y475–515 和右转耳下至下颌 x305–475 y430–515 的 8 位通道差 P99 分别 5 和 4，未见新发片投影或颈色硬圈，原颏底小起伏仍可辨。正面 x420–440 y595–655 和对侧领内未见新增戒形，原绳根与白边旁仍有碎点。腋窝下缘、卷袖内圈、腰封上沿见局部对照末三行。create-game-assets 实检 27 张 768² 和 14 张 2048²。
- 独立 5 px 扩边，剩余空隙按最近扩边填充。在线性域逐级 2×2 平均，法线重归一，计算至 64²。512、256、128² 均另存并在同机位实际换图渲染。表中前两列为缩小块覆盖异岛的原核心像素，后两列为洋红/绿色压力图双线性放回 2K 后偏差 >1% 的核心像素。相邻同压力色可漏报，另看异岛统计。

| 分辨率 | 面颈异岛 | 肩袖异岛 | 面颈双线性 | 肩袖双线性 |
| --- | ---: | ---: | ---: | ---: |
| 1024 | 0 | 0 | 0 | 0 |
| 512 | 0 | 0 | 10 | 25 |
| 256 | 2590 | 15384 | 10703 | 35856 |

512² 双线性压力偏差最大 2.45% / 2.65%。[256² 衣身](Proof/Arm_Mip3.png) 腋侧和腰上开始出现亮点，[128² 正面](Proof/Front_Mip4.png) 绳根、白边和胸口串色明显。后续应减小碎岛数量、让白边与深衣及皮肤分片留足采样间隔，重新检查缩小。UE 侧待 TA 核实压缩、实际 MIP、角度过滤、眼睑形变与原三槽预算。未验整身或正式发布。

另列 B03f 9d72c8c 同版复拍检查，保持 Hem05 14b3b18 单替换与[原面号](../Hem05/faces.csv)。TA 报 f73 前 6.25 ms 左裤约 2 mm 交线，玩家向未命中、技术正面可见。复查 Step30 f72–79、315–326 右衩补边与左带尾，R134–135、P001–003 内沿细点。该项仅列待测，本批未改腰摆。

## 离线复跑

从 ART-29 工作树启动，指定 Blender 5.3、TA 7b34449 的 QY_01_FitB_Study.blend 独立副本为 $study，沿用 [Wear](../PreflightB/Wear.md) 的 $compressed。两者在 face_proof.py 校验 SHA-256。Python 使用 NumPy、SciPy、OpenCV。输出根选新目录。

```powershell
$d='SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29'
$work='Saved/ART29/BakeRepeat'
New-Item -ItemType Directory $work -ErrorAction Stop
$blOpts=@('--background','--factory-startup','--offline-mode','--disable-autoexec','-t','6','--python-exit-code','1')
& $blender @blOpts --python "$d/bake_source.py" -- "$work/stage"
python -B "$d/bake_zone.py" "$work/stage" "$work/maps"
& $blender @blOpts $study --python "$d/bake_preview.py" -- "$work/maps" $compressed "$work/proof"
python -B "$d/bake_audit.py" "$work/maps" "$work/proof" "$work/audit"
& $blender @blOpts --python "$d/bake_verify.py" -- (Resolve-Path "$d/Assembly/Zone02").Path (Resolve-Path "$work/proof").Path
& $blender @blOpts --python "$d/bake_verify.py" -- (Resolve-Path "$d/Assembly/Zone02").Path (Resolve-Path "$d/Assembly/Bake02").Path
```
