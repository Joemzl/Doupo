# 萧炎 · 少年期 · 青衣 | ART-29 试绑 B 下摆三件

第一章 1-3，PM-28 可动性试修。接手顺序为 ANIM-03 同版复核，TA-10 统一驱动，主美与制作人审形。原 QY_01_FitB_Study、Hem02、动作、腰封和锁序件未写入。此包只交无绑定的局部形变，不进入正式拓扑或烘焙。

## 同版取件

从 ART-29 工作树的 `SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29` **复制** [hem_b03.py](../../hem_b03.py)、[Hem03.blend](Hem03.blend)、[index.json](index.json) 到本岗临时目录，保留后两者相邻。清单按物体列出 Basis 坐标、面环索引及 UV 的 SHA-256、零基改点号和库摘要。库 SHA-256 为 `5db1a46a6ede520985e50fddfbc15ee063dfec6331bf29561f40cc89e42d8765`。上游为 d48f911 的 Hem02 三件，网格和 UV 逐件回读对齐 7b34449。使用实际 LFS 文件。切勿把库内物体覆盖到试绑件、把 Hem03 键直接叠到已蒙皮的姿势或把两版避让相加。

在 ANIM-03 b2454bf 的 trialb.py 同版环境内，首次 init() 后只准备一次。以下路径变量由调用者指向自己的副本，matrix 为 TA 原函数，base 为 init() 的结果。

```python
import runpy
from pathlib import Path
lib = runpy.run_path(str(Path(copy_root) / "hem_b03.py"))
delta = lib["prepare"](base, Path(copy_root) / "Hem03")
# 每次写入骨姿、拳形并刷新依赖图后，沿用原有的这一次 update
hip = update(14)
lib["apply_once"](base, matrix, delta, hip)
# 再取 evaluated_depsgraph_get 和 cross()。下一姿仍从 update(14) 重算。
```

prepare 只加载三件网格数据，校验摘要、点序、UV、Preview 和实际改点，读完卸载。偏移以骨盆局部毫米表示，apply_once 仅写临时 Preview；原 TA 更新负责重置。禁在同次 update 后连用两遍。已实测替换库摘要与内衬面环摘要两种负例，均拒载且八件 Preview 坐标未变。关闭试件即可回退，或仅运行原 update(14)。若缓存或摘要不合，停止套用。

| 部件 | 改点 / 原点 | 处理 |
| --- | ---: | --- |
| QY_FrontFlap | 2173 / 7205 | 原左右抬腿叠加时中心过翻。仅在 X −80 至 97、Z 925 mm 以下允许中缝回落，最大合位移 136.45 mm。按原混合矩阵反解，锁腰口与大腿外侧高弧。 |
| QY_Facing_L | 455 / 468 | 白压线与左衩返边保留厚度，移量不超过 5.68 mm，Z 1042 mm 以上不动。 |
| QY_Lining_L | 440 / 520 | 13 环各 40 点，首尾环钉住，中部顺腿收褶。86°–96° 顺髋翻转内褶，X 最多收 14 mm，Y 在 ±6 mm 内。 |

仅示范 B 前跑。取 TA 的左髋角和左腿方向 X，前摆权重为 smoothstep(42°,76°) × smoothstep(0.03,0.19)。f13–15 依次 1.000 / 0.945 / 0.446，f16–20 均 0。此处不设新驱动。未移动腰结、带尾、腰封、手腕、五指、骨骼或权重。腰结附近的小破色由补边搭接缓解。保留 TA 原折量与 Swing，勿叠加早期强收摆试验。

## 验证

[同光对照](Review.png) 与 [采样表](samples.csv)。24 fps 零基 f13–20，A 为左前、B 为后，列 1 原动作原片、2 Swing 原片、3 Swing 换片。均同一试身，补边与内衬按 225ab87 同步预览色，沿用 7b34449 腰封权重，未合入 TA 后续同权或收步。30 张 512² PNG 经 create-game-assets 的 asset_report 和 build_preview_sheet 核对。

左掌与五指对十件采用 ANIM-03 相同 BVH 口径。0–1.3 s，120 Hz 含端点 157 次。原腕路原衣片和只换片均 31 次有交，单换 Swing 和双换均 0 次。f16–20 原 339 / 1227 / 1414 / 1385 / 315 对，只换片 363 / 1131 / 1302 / 1314 / 323 对。腕心三轴对 swing.csv 最大绝对差 0.00502 mm。由此保留动作候选幅度，未测最小可用幅度。以下按 Swing 原片 → 双换列相交面片对数，i = 5 × f。

| 帧 | 前摆对左补边 | 内衬对左补边 | 内衬对左裤 | 外层对左裤 |
| --- | --- | --- | --- | --- |
| 13 | 51 → 0 | 50 → 0 | 170 → 175 | 0 → 0 |
| 14 | 51 → 3 | 60 → 30 | 133 → 147 | 0 → 0 |
| 15 | 51 → 0 | 59 → 28 | 219 → 208 | 0 → 0 |
| 18 | 51 → 0 | 0 → 0 | 146 → 145 | 0 → 0 |

- f13 中缝回落，白边顺着外抬腿走，原开口透背景的大片缺口收住。f14 高抬下仍有深色内面及内衬搭接。未靠加壳、删面、缩薄整摆或改变手型遮挡。
- 全 157 点，双换相对单换腕路，三件外层（前摆、左补边、左带尾）对左右裤、左袖口、左前臂，以及四件各自非共点自交均无新增计数。原有问题仍在，包括 f20 外层与右裤 190 对，f13–20 前摆自交 7、带尾 2。内衬对左裤峰 309 → 285，对前摆峰 278 → 220，但仍分别有 61、11 个采样点计数增加。仅凭计数无法裁定内侧可见穿帮，需 TA 与主美看全身实机连续片。
- 未测新腰封同权、任意相位混合、后跑 f59、镜头极限、正式 UV 和 UE。TA 负责统一驱动，未放行成品。原件不变，撤掉 apply_once 即可复测 Swing 原片。

## 离线复跑

[复核脚本](../../hem_b03_test.py) 用 Blender 5.3 后台空启动。把 TA-10 7b34449 的 QY_01_FitB_Study.blend 复制为私有试身。另备输入文件夹，放 ANIM-03 Arc 的 Swing.blend、swing.csv、上一级 Ground_JumpB.blend，及 ANIM-03/Saved/Anim03/TrialB 留存 panels.npz 与 fit_b_movie.py（副本名 ta_movie.py，摘要 d35e4f57 开头）。脚本逐一锁定散列。勿用 TA 正在更新的同名新脚本。以下变量 d 指 ART29 目录，fit 指私有试身，inputs 指输入文件夹，fresh 是尚不存在的输出目录。

```powershell
& $blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 $fit --python "$d/hem_b03_test.py" -- $inputs $fresh
```

重建独立参考库时，在空启动下用 hem_b03.py 替代复核脚本，不传试身，双横线后传 HemStudy02/Hem02.blend 和全新输出目录。Blender 二进制重存散列可能变化，须配套新索引。接件请直接使用已发布的库与索引。
