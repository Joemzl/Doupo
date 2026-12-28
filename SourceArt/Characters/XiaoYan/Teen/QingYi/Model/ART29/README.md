# ART-29 · 萧炎 · 少年期 · 青衣 · 全身自然姿

[修订头身装配、试绑副本与两姿验证](Assembly/README.md)。第一章第一关 1-3 萧家后山，制作人 PM-24 放行单次全身小样。基线 cd00fb1。原件与审形图交主美、TA-10 复核，限项目内使用。旧版装配采用 ART-28 独立头，仅供历史复查。ART-30 从本页的工坊原始 GLB 连同原头开始，见[现行方案](../../../../../../../docs/art/ART-17.md)。

[工坊原始 GLB](Full_v01/Received/original.glb) · [四路与脱敏回执](Full_v01/Received/manifest.json) · [未运行时清单](Full_v01/manifest.json) · [配方](Full_v01/recipe.redacted.json) · [网格量测](Full_v01/Review/mesh.json)

![同光六向，基础色与灰模](Full_v01/Review.png)
![自由、越肩视角](Full_v01/Camera.png)

## 来源和单次运行

- 青衣 v01，主美 ART-27 `65a8a89` 的 Full 独立 PNG。正、背、人物左、人物右 1024²，发尖 64、鞋底 960。人物左鼻尖朝画面左、金带尾近侧，人物右相反。原稿、母稿和分图摘要核过，LFS 指针匹配，未使用 Head 端口。
- 独立 Doupo_ART29_XiaoYan_Teen_QingYi_Full_H35_v01，四路 out 直接接 m_full。H3.5 精细几何、24 万面上限，标准贴图、原图对齐、PBR、UV 开启。高面数为卷袖、手指、带结和衣缘留量，发行另做拓扑预算。原始配方备份只在本树 Saved/ART29。版本和工坊入口同 ART-28。
- 2026-12-27 用户确认个人积分渠道。预检已查 12 个工作树 pending、对应工作流历史、配方 SHA-256 与四路来源。实际面板 Tripo H3.5 多视图 4/4，个人积分已选，团队未选，无额外费用提示。21:52:28 北京时间单次触发，m_full 在 21:54:00 成功，回执起点至节点完成 91.886 秒。保留 pending，未切换、充值或重投。授权的头部和全身各一次均已使用。
- 运行 `efcdb205-19a2-43a9-a772-8130ca0a1fc5`，作业 `job-45c66e63-f9ae-4f6a-9f48-c1babb20e3c4`，同节点 request_id 和 job_id 本地云端相符。check_tripo --run 和 --local 均通过。reused=true、history_reused=false、observed_original_request=true。估价与实际用量未列，结算 unknown。仅证明此次取回对应输出，不推断全新推理或免费。原始回执留工坊。

## 审形与采用范围

Blender 5.3.0 空场读回，脸由 +X 绕 Z 旋转 −90° 到 −Y，人物左为 +X。脚底置零，发尖 174 cm。131,519 点，239,460 三角面，单材质，一套 UV，Color / ORM / NormalGL 各 2048²。按接缝分索引读入有 23,000 条边界边。临时副本按 1e-6 原始单位焊点后 119,686 点，单一连通体。原始灰模与基础色使用同一漫反射和灯光，不叠法线或高光。六张正交机位逐通道 768×1280，自由与越肩透视 1280×800，均为 Blender 审形机位。create-game-assets 的 asset_report 与 build_preview_sheet 已检查四图、输出和拼版。

- 采用身型、交领青衣、白边卷袖、腰带、黄尾、裤靴及手臂自然姿为分件来源，保留内嵌贴图。全身原头仅用于对位。正面估计颏高约 145 cm，现头偏长，后发几乎落在白领上，换头后按独立头颏 146.8、眼 155.9、发顶 174 cm 复测。
- 腰带尾在人物左，贴近膝外侧。需独立分件，临时转轴约束，复查抬膝、转身、急停。衣摆、古戒和领缘与身体相连，不能直接按独立附件理解。手与指缝需分辨和重布线。脚踝截面横向有偏移，匹配 TA 骨位先调网格。保留自然姿，另做 A 姿，不改公共骨架。
- 未验正式拓扑、UV 重叠与烘焙、完整手指、试绑、动画、引擎表现、性能和最终采用。尚非发行资产。

## 复验

在 ART-29 树根执行，新输出目录不可已存在。取回时复用 ART-28 发布的通用 recover.py，仅传本版清单与本次运行号。已归档无需再取回。

~~~powershell
$d = 'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29'
$rec = "$d/Full_v01/Received"
python -I -B -X utf8 .agents/skills/magiclomix-modeling/scripts/check_tripo.py "$rec/manifest.json" --local
& 'D:/Softwares/blender/blender.exe' --background --factory-startup --offline-mode -t 6 --python-exit-code 1 --python "$d/review.py" -- $rec Saved/ART29/ReviewRepeat
~~~
