# 萧炎 · 少年期 · 青衣 | 整身材质与正式发布

当前版本请看 [CL05Nape 后颈定版](StudioCL05Nape/README.md)。下文保留首次 CL05 发布记录。

第一章 1-3，PM-28。制作人、主美选定原版 [CL05](CL05.md)，排除 [CL05P2](CL05P2.md)。TA-10 释放 bbbf1f0 的正式目录 `Content/Doupo/Characters/XiaoYan/Teen/QingYi/`、[原 Release.json](History/CL05/Release.json) 与 [原 Release.sha256](History/CL05/Release.sha256)。4cb6215 只固定两份回执为 LF。后续由制作人合入，CL-12 核普通入口和原速动作，主美核同版画面，QA-02 复核正式构建。以下主关图均属发布前对照。

## 交接与复跑

- UE 5.8.4-58902052，`/Game/Doupo/Characters/XiaoYan/Teen/QingYi/SK_XiaoYan_Teen_QingYi`。+X 前，Z 上，厘米，按胶囊底挂接、Idle 出生，位移只由程序驱动。原 QY_01、39 键、三槽及掌指数据沿用 [Body04](Body04.md) 和 [Stage4](Stage4.md)。源形 cb020d9、UV b0921be、ART-29 整身烘焙 f553785。63 件 155148 点、300426 三角，UE 渲染点 196375。22 骨、63 段、2393 采样键、3087 回读时刻，最大骨点差 0.08458 cm。实际 CL 判定、过渡与释放时钟仍由 CL 复核。
- [完整数据](Bake05.json) 含原始图集摘要、固定照逐幅机位和摘要、两轮主关实测、各级眼颈取样与木桩复核。正式 74 包共 69551116 字节，Git LFS 对象逐项与全表一致。CL05 独立空工程首导和重开后所有包相同，原始回读在 TA-10 树 `Saved/TA10/CL05/QYTest/cold.json`，摘要见 readback_sha。按裁定直接发布已冷读原包，无二次导入或改引用。65 个角色主包在 packages，另 9 个在 surface_packages，all_dependency_checked 为 74。外部只有引擎、脚本及 ACL 设置，无 Trials 或 Saved 资源依赖。原 FBX 路径仅编辑器来源记录。
- Release.json 的 LF 摘要 `d833cc06027e38782f753f09868dc56ea4513eb688ed563fa569fcaea8fdc5b8`，Release.sha256 的 LF 摘要 `17f3ef32838ab6b6d13f26b0b8ad08ea820faf35e19e94be11a9a49b667862bb`。两者已通过 Git 检出过滤器复算。工作树根运行 `python Tools/TechArt/TA10/release05.py`，默认只复核。QA 的 live.py 用 --rig 指向 Release.json、--content 指向 Content，65 主包已通过。正式入口包件缺失时不得降级到旧件。
- 原版衣料 ebc41b92…，Head、Cloth 各用 Portrait、Arms 的 BaseColor、Normal、ORM，Detail 读角点颜色。仅底色 sRGB，Normal 绿通道只翻一次，ORM 按 Masks。分组分别为 Character、CharacterNormalMap、CharacterSpecular，LOD Bias 0，正常流送。UV05 已含 Jaw03，不重复改色。对照原三角、形态、角法线和 Atlas05 逐角回读，切线向量最大差 2.43×10⁻⁷。渲染侧未逐角还原压缩缓存。
- 固定照、日志和各版本 PNG 留在本树 Saved。脚本在 Tools/TechArt/TA10，按 bake05_check.py、surface05.py、cl05_report.py、release05.py 分开执行。逐张图及交接证据由 surface05_check.py、bake05_client.py、compare05.py、veil_d01.py 与 bake05_proof.py 复核。后四项依赖同版工作树实拍。合入后无需迁移 Saved。

## 同光原照与主关

TA-10 树 `Saved/TA10/Lineup05/Studio/CL05/` 的 capture.json 和 24 张 1024² 原图与发布版相同。lineup05.py 用独立 QYTest 的 FitBPreview，按清单在该副本装入全部非动作包和 A_QY_Idle，TA10_SET=CL05 后台 RenderOffscreen，技术照全驻留。使用未保存的空场，五盏固定白光、手动曝光、同一零秒姿态。服装、头发和材质不改，机位绕人物切换。切姿后冲刷并重复采样，核实际形态再出图。此组用于看形体与衔接，实机亮度只认玩家镜头。

| 画面 | 原图文件名 |
| --- | --- |
| 近脸、全身 | Head_ 与 Body_ 分别接 Front、P38、N38、P90、N90、Rear 及 .png |
| 眨眼 | Half_、Closed_、Reopen_ 分别接 Front、P38、N38 |
| 双手 | Grip_Open、Grip_Half、Grip_Fist |

P 为相机向人物自身左侧，N 为右侧。正面、+38°、−38° 与睁眼相比，最大通道差超过 15 的半闭像素为 4495、2949、3107，闭眼为 6963、4657、4847，复开全部 0。两手 Fist_L/R 的 0、0.5、1 均有形态读数与画面变化。首次 P2 试拍退出时 Python 插件异常，已清理该组无效图，改用局部生命周期并主动释放场景对象。Studio 两组均正常退出且零警告。交付仅取 CL05。

CL-12 树 `Saved/CL12/Bake05A/Run/`，d555ab2、6dea8b98，固定 30 Hz HUD 试装。第 0 至 450 帧每 15 帧实查六图，31 组始终为 Portrait 256²、Arms 512²，无需因单独离屏固定器的 64² 加开场等待。f30 地面、发束、肩、腰褶、下摆、裤、腰带、带尾的显示亮度分别约 151、32、50、21、37、20、112、84。正式启动、显存压力、低级串色和实机表现另验。

同一客户端树 `Saved/CL12/Bake05B/{Run,Turn,Six}`，d4fd5aa 的 31bd3ae6、0cfdb459、f3c4989a。对照 `Bake05P2/`，797bf4f 的 1530d5ba、8d9753d6、eaf62c0d。每版解码 23+22+88 张，同帧编号对应。另看转向 44/119/194/269 和六招 1229/1258/1289/1318/1349/1378，玩家距离未见稳定读形增益。两次构建、粒子及帧间噪声有差异，按同框小窗比较，不作全图因果判断。

| Run 样本 | CL05 亮度 | P2 亮度 |
| --- | ---: | ---: |
| f104 后腰暗处 | 2.48 | 2.29 |
| f189 后腰暗处 | 2.88 | 3.54 |
| f290 后腰暗处 | 2.59 | 2.84 |
| f189 带尾暗处 | 2.34 | 6.03 |
| f290 带尾暗处 | 2.67 | 6.53 |
| f30 带尾亮段 | 84.02 | 98.28 |

小窗按原版显示 Y′ 1–5 取同坐标，f30 取整个窗口。后腰 407 像素均未到 8–12。原版保留扭身暗褶和带尾中段近黑这一 P2 限制。无需改发色、底色、场景曝光和灯位，未带入 MoonA/B、Warm 或 P2 的着色。

## 技术诊断边界

- `Saved/TA10/BWear/Wear/Bake05UE08/` 为 UE08 试灯。Auto 仅 64²，Full 全驻留自动采样，Mip0/3/4 强制采样 2048/256/128。Auto 在发梢、领边及后摆有串色和锯齿，Full 的背部黑剪影未在主关重现。Warm/Turn/Turn.mp4 为试色旋转，双视角每路 120 帧、30 Hz、4 秒，只查带尾，禁止作为正式动作片。
- 低头 Down2 右颈 x433–455、y608–640，以底色 R>170 且受光 RGB 均值<55 计。Raw 为 33，Full 为 12，Both 为 11。保留 Detail 衣身含面 12409 的肤色背面补偿，(448,631) 从 19/13/7 到 146/140/131。颈面 2301 两反向角仍有近景小暗点。额外投影方案收益低，未改变头颈法线。左带尾保留 Curve 0.50、白纹及尖端，无自发光。
- 场景 VeilD01 用 UE08 原 35 包加 M_TrainingTarget_Veil，SM_TrainingTarget 和默认材质原样。两场 3960 与 1980 帧，分别 927 与 498 帧使用遮挡材质，各 12 次重置均恢复，结束为原材质。只能按开关临时换槽，勿替代原木桩。此处仅核早期实物与复位，后续状态变化及正式版本由客户端另验。
