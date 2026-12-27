# ART-29 · 萧炎 · 少年期 · 青衣 · 试绑 B 暗线排查

第一章第一关 1-3 后山。角色岗给主美、TA-10 和制作人。依据 TA-10 7b34449 的 TrialB.md、SleeveA/B、FitB_surface.json 和实物副本，以 c902ffd 锁序件和 603bb1d 原 GLB 核源。未修改已发布的角色、动作、绑定或 UE 文件，未烘焙。试验只运行于本机 Blender 5.3 内存。

[七机位六通道图](Sheet.png) · [三组隔离及腰封对照](Tests.png) · [面索引、射线、原件摘要与接缝](results.json) · [腰封逐姿](Weight/weights.json)

## 当前可交 TA 的两处调整

**腰封上边锯齿来自上衣与腰封配权分离。** [右闪原图](Weight/Belt_1Before.png) · [只调上衣权重](Weight/Belt_2After.png) · [前侧原图](Weight/Front_1Before.png) · [前侧试调](Weight/Front_2After.png)。腰封无退化 UV。右闪背机位左上齿口 (12,417) 首击腰封面 2678 背面，区域内有 364 个背向样点。静态上衣与腰封 180 对同位点准确对齐，右闪时全部分开超过 1 mm。下缘另有原绘色黑边，例如静态背面 (240,300) 面 1483，单调权重不会消除这条颜色。

| 原动作采样 | 原同缝最大差 mm | 试调后 mm | 上衣与腰封 BVH 三角对数，前 → 后 |
| --- | ---: | ---: | ---: |
| 静态 | 0 | 0 | 16 → 16 |
| 右闪 130 ms | 41.68 | 0 | 187 → 20 |
| 后闪 166 ms | 35.39 | 0 | 136 → 23 |
| 前跑循环 100 ms | 15.90 | 0 | 119 → 22 |
| 后跑源段 200 ms | 16.47 | 0 | 7 → 15 |

建议 TA 在 B 的独立副本试 [waist_trial.py](../../waist_trial.py) 中的 trial。仅 QY_Tunic 的 3,195 点受影响，腰封和其余件不动。参考姿 Z≤1086.190 mm 取 pelvis 1，至 1175 mm 将 t 从 0 线性推至 1，原权重乘 t²(3−2t)，pelvis 补余量。高于 1175 mm 不动，双袖及领的同位点最大错位仍小于 0.001 mm。交叠计数含共边，后跑计数有增加，需重查后跑和扭腰。四个动作均使用对应源动作直接采样，衣摆保持 Test_Rest，不能代替全套动态衣摆。

**内衬和人物左侧开口的两块补边渲染发白。** [原后视](Tail_1Lit.png) · [只同步材质](Sync/Tail_Synced.png)。角色岗交付 Hem02 时只写了预览 diffuse_color，五个材质槽的 Principled Base Color 仍为默认 (0.8,0.8,0.8)。[hem_preview_color.py](../../hem_preview_color.py) 中 sync_materials() 仅对 QY_Lining_L、QY_Facing_L、QY_FacingRear_L 克隆五个常色槽并同步，二次调用改动 0 槽。线性 RGB 分别用内衬 (0.024,0.051,0.063)、青边 (0.035,0.082,0.098)、白边 (0.79,0.81,0.87)。TA 若已用 diffuse_color 转 Detail 顶点色，先查读回值，避免重复转换。该项只解决颜色，内衬与左裤的 133–294 对搭接仍按 TA 的 B 记录待动态检查，未裁掉遮缝面。

## 主美与角色岗修整范围

- **右肩波浪线以原底色为主。** [静态底色](RestArm_2Color.png)、[右闪背侧底色](DodgeBack_2Color.png)、[同帧灰模](DodgeBack_4Clay.png)、[前侧法线](DodgeFront_5Normals.png)。右闪沿用 TA 的右闪 130 ms、源帧 8.8。文件名 DodgeBack 和 DodgeFront 表示该次右闪的背侧和前侧机位。静态 (218,235)、右闪背 (209,250) 和前 (240,230) 分别命中右袖原面 5091、5877、4044。三个框中 8,162、5,576、6,352 个衣装命中均非背向、非翻边。背侧样点无光 RGB (0,20,27)，受光 (56,62,65)，去法线贴图及金属粗糙度差异 (53,60,63)，灰模 (174,174,174)。156 对右袖缝同位，仍有 19 对三角接触。先局部修原图投射暗痕，保护宽衣褶。腋窝深暗和内折在灰模仍可见，另查实际抬臂压褶，不能靠整体提亮消除。
- **后领顶缘碎齿同时受翻边与遮蔽影响。** [原光](Isolate/Collar_1Original.png) · [仅翻边换中性材质](Isolate/Collar_2Turnover.png) · [再关网格投影](Isolate/Collar_3ShadowOff.png)。顶缘 x=201–294、y=194–201 的 649 个衣装命中里，按无光显示码值 0.21R+0.72G+0.07B<140 筛得 95 点，全为新增翻边。其受光中位 RGB 依次 (90,106,113)、(176,177,177)、(201,202,202)。仍见形状尖齿。先重整顶边内折绕序、厚度和独立 UV 岛，再修白边扩色。领底 (235,298) 面 2782 为原绘暗线。颈肤色硬边另属头、颈分区，留材质阶段。右闪本副本头领接触 57 对，与 TA 早期 FitA 87 对属不同基准。
- **带尾背面受光敏感，未复现 UE 整条近黑。** [无光](Tail_2Color.png) · [有光](Isolate/Tail_1Original.png) · [去投影](Isolate/Tail_2ShadowOff.png) · [只换背灯位置和方向](Isolate/Tail_3LightRear.png)。背机位 x=172–303、y=226–377 的 5,435 个带尾命中全为原外层朝镜头面。无光 RGB 中位 (254,177,14)，受光 (104,69,1)，去贴图法线等材质变化 (103,68,1)，关网格投影 (120,83,2)，背灯改为正对自由段 (222,182,128)。不建议整条增亮。原件有 19 个外面角法线均值与面法线反向，另有 390 个翻边三角要重展。请 TA 在 CL-12 M1_00234 对应月下机位隔离 Base Color、World Normal、双面、阴影和 AO，确认实际 Cloth 纹理、mip 与背光。

## 索引和保留边界

离线按 assemble.py 重新读取工坊原 GLB，按原分件规则核十件外层的逐角 UV 与底色图像像素摘要，全部与 B 相同。逐件三角序与 FitA 锁序摘要相符。下表为零起三角索引，检查阈值为 2048² 上 UV 面积小于 10⁻⁶ 平方像素。合计 5,694 个近零面全部来自 binding_edges 的 1.7 mm 试绑挤出。衣领仅算 Cloth 是 860，另 16 个在肤色槽。不能把全部退化面直接判为可见暗线。

| QY_ 后缀 | 原面保序 | 翻边待独立重展 | 新顶点区间 |
| --- | --- | --- | --- |
| Sleeve_R | 0–7613 | 7614–8173 | 3947–4226 |
| Sleeve_L | 0–7337 | 7338–7889 | 3807–4082 |
| Cuff_R / Cuff_L | 0–4765 / 0–4763 | 4766–5309 / 4764–5307 | 2519–2790 / 2518–2789 |
| Collar | 0–5787 | 5788–6663 | 3114–3551 |
| Tail_L | 0–7554 | 7555–7944 | 3873–4066 |
| FrontFlap / BackFlap | 0–12469 / 0–8859 | 12470–13765 / 8860–9791 | 6557–7204 / 4662–5127 |
| Tunic / Belt | 0–18406 / 0–2982 | 无 | 无 |

保留上衣对右袖 156、左袖 162、领 174 和腰封 180 对，逐点见 results.json 的 seams.rest。保留 [腰结及侧开衩映射](../HemStudy02/map.json)。B 默认 Test_Rest 下带根与腰封 50 对中 23 对超过 1 mm，最大 2.36 mm，需与左带尾形态一起复测。原件不回写。正式局部重拓扑如需改序，交带新旧映射的独立副本，由 TA 重算权重、形态和法线。

下一轮先复测上表五姿、低头 20° 叠转头 45° 和耸肩 12°、抬臂及反侧抬膝。再测 [七个指定动作样点](../HemStudy02/README.md)、F100–102 和 F145–146 前后连续帧、30 基础和 15 短打，复核腰线、左衬开口、领顶和右腋。未完成正式重展、烘焙、UE 对照和性能验收。

## 复跑

坐标以 480×540 PNG 左上为原点。原材质、只保留底色的受光材质和灰模用 AgX，无光底色、平滑着色法线及背面标记用 Standard，数值为 PNG 显示值。法线图为世界着色法线映射至 0–1，背面图橙红表示背向。射线在像素中心取第一命中，统计只含十件衣装，抗锯齿边缘可能混色。57 张含两张拼版经 create-game-assets 图像检查。脚本不输出绑定版本，使用本机试绑 B 副本、新目录和 Python NumPy、Pillow。

~~~powershell
$d='SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29'
$b='Saved/ART29/TA10_7b34449.blend'
$a='../ANIM-03/SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/QY_TA10_ANIM03.blend'
$o='Saved/ART29/CheckB'
foreach($row in @('surface_views,Views','surface_trace,Trace','waist_trial,Weight','hem_preview_color,Sync','surface_isolate,Isolate')){
    $script,$leaf=$row.Split(',')
    $target=if($leaf -eq 'Views'){$o}elseif($leaf -eq 'Trace'){"${o}_Trace"}else{"$o/$leaf"}
    & 'D:/Softwares/blender/blender.exe' --background --factory-startup --offline-mode -t 6 --python-exit-code 1 $b --python "$d/$script.py" -- $a $target
    if($LASTEXITCODE){throw $script}
}
python -B "$d/surface_report.py" "${o}_Trace" $o "$o/results.json"
~~~
