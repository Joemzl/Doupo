# 萧炎 · 少年期 · 青衣 | B03f 试装

第一章 1-3，PM-28。**只取 03f，03c/d/e 为未发的中间对照。可进客户端复拍，腰摆尚未验收。** CL-12 在 [B03b](Wear03.md) 和 [PassSide](Pass.md) 原依赖上，仅增加本目录 Content 下同路径单网格，切换到 `/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v03/SK_QY_FitB03f`。SHA-256 为 `da75e2a8a6d93e3f8207974ca68aaa592a270b99af65d999cd4d9b2da661aa05`。回退直接用 B03b。禁入正式路径。

角色、主美和动作岗按 14b3b18 Hem05 **单替换**六键，保留原右裤修复、左 18° 右 12°、五指、带根和 6 mm 外放。TA 调整横跑带尾、左右裤、内衬随动与前摆内折。03e 内衬与左裤仍交，03f 进一步约束下沿并收回内折。使用 cdb4572 FaceP1 一次。UE 冷读 22 骨、39 键、三槽、116 项依赖未变。+X、脚底 0、Idle、胶囊底、QYFitB::Apply、所有时钟与旧版一致。

原片在 TA-10 的 `Saved/TA10/BWear/Wear/Review03f`，H/R/D/B/S/P 六组 609 帧。横跑 96 个采样及 428 个近绕采样左带尾对裤零交，R134–135、P001–003 大尖片收回，仍有细点。UE08 的 `Focus05` 取 b/f 两组 Player 和 Zoom，Step30 零基 72–79 和 315–326。按日志镜头和主取段重建，未带客户端 IK、场地桩和曝光。右衩和补边近看仍碎，前跑加密样本发现一处左裤微交，仍需复核。请 CL 在原关卡同钟重录，角色岗留意补边，主美单独审可见程度。带尾暗面归材质阶段。

## 角色岗接件与复跑

接件版本 `9d72c8c`。只读 [B03b 装配](Assembly03.md) 的预备工程、骨架、动作与缓存。在 TA-10 工作树运行 `Tools/TechArt/TA10/` 下脚本。角色岗只需读源和调用装配，不需写 TA 工程。要改补边，请返回保持原点序、面序的部件和原顶点号，注明基于哪个阶段。不要把 TA 的内折再烘回 Front05。

1. 从 7b34449 的 `QY_01_FitB_Study.blend` 新副本起步。Blender 5.3 后台、工厂偏好、离线且禁自动执行，设置以下五个进程环境变量均为 1。通过 `runpy.run_path` 读取 `wear_p1.py`，断言 `revision()` 等于 f，只调一次 `hem_release()`。使用返回字典的 `obj` 和 `data`。不要对输出再次装配。

   ```powershell
   $env:TA10_PANTS='1'
   $env:TA10_SIDEFIT='1'
   $env:TA10_INNER='1'
   $env:TA10_HEM05='1'
   $env:TA10_LINER='1'
   ```

2. 实际顺序为 soft → relief → `hem_right.replace_trial`，在原六键处直接使用角色 `Assembly/Hem05/Front05.npz`，SHA-256 为 `cc6bda2c27486502d90c2ebf109faff2ebe771fa946188d058f9a2e81867107c`。保留原签名检查。Hem04 不再叠加。随后全键 6 mm 左尾渐移 → B03b 右裤 `pants_trial` → `side_relief` 的 Spread 左尾与双裤、左内衬 13 圈 520 点分配 pelvis/thigh_l → `inner_relief` 的 HemDrop 内折与左裤回折 → `liner_relief` 的内衬下沿和 Spread_R、HemDrop 局部高度。第 4 步重拓扑后须重算索引、内衬圈与权重。
3. UE 导出另设 `TA10_SKIN=FaceP1`，按 Assembly03 流程运行 `wear_skin.py`（自带以上装配），`wear_ue.py` 两个独立进程，`wear_review.py` 及 `wear_decode.py`。试片目录为 Review03f。使用同一组变量运行 `wear_spike.py`、`wear_sideview.py`、`wear_adjacent.py`、`wear_circle.py -- --hem04`（沿用旧开关选择试装分支，实际前摆由环境指定）、`wear_probe04.py`、`wear_hem.py`、`wear_pass.py`。仅 `wear_side.py` 额外开 TA10_PASS=1。全部使用 UE 压缩回读姿态回代 Blender，区别于 UE 实时形变像素检查。
4. [Zone02](Zone02.md) 只接 Portrait 38548 面和 Arms 48409 面，`face_zone02.callbacks()` 已含 P1，禁止再叠 FaceP1。提供每区零基面号、角点和贴图摘要，注明法线绿通道方向、ORM 通道和 AO 是否已混入底色。使用分区材质时保留其余面 UVMap 与原材质。只在隔离工程试装。TA 样灯 `wear_face.py` 取 TA10_BENCH=Reference，换局部试烘件后改 Baked，目标 `FitB_v03/SK_QY_Zone02Study`。对照原光、基础色、世界法线，正面和 ±38° 睁半闭、抬低头、右闪 130 ms。另做带纹理流送的 MIP 检查。当前未接到试烘贴图。

## 本版独立复测与交接

[回读与计数](Wear03f.json) 由 `wear_report.py` 在本树 Saved/TA10/BWear 汇总。先在隔离工程完成导入和冷读，再从已验的临时 Content 拷出本版 SK 核摘要。首导出现 FBX 绑定姿势警告 4 条，UE 重建成功。两次独立冷读均零错误、零警告，原依赖签名不变。

- 前跑起停 157 点、同相斜混 657 点。双掌、双侧五指、前臂、袖口对前后摆、左补边、左后补边、左带尾、左内衬、腰封、上衣、双裤、头均未相交。66、82、95、108 双向近绕合计 428 点，对前述前五件另验手臂，同样未交。双裤对这五件无交，靴间无交。中档最大支撑偏移约 1.10 cm，最低鞋底约 −0.23 cm，未套客户端落脚修正。
- PassSide 的 UE 60 Hz 骨姿插值至 120 Hz，每侧 48 个独立时刻。03b 左尾对裤相交 8+9 个时刻，03f 为 0。两侧前摆对双裤、左内衬对左裤也为 0。两向转跑共 1056 个混合姿态只验靴间和两裤间，均无交。后撤 208.33 ms 左尾对左裤无交。不能外推到所有追转和受阻过渡。
- 原 P002 黑尖射线命中 QY_FrontFlap 下沿，叠加 HemDrop 和 Spread_R。P005 和 P015 另有左裤内折。修后 R134–135、P001–003 大尖片消失，P002/003/005 的旧尖点窗口无前片命中。高反差放大仍见数个短锯齿，P015 衩内仍有小折角。PassSideL 的左内衬与左尾有 5 点在腰内重叠，六向均受遮挡。左尾与前摆在根部持续接触，左横跑 14 点可从正面射达，玩家方向为 0。右横跑内衬与后摆有 4 点可从玩家方向射达。交线射达并不直接等于屏幕破面。
- 前跑对齐 120 Hz 编号 28–44 加 12 样相位，每 1/480 秒复查一次。R087 对应 f73、0.4 秒。左裤对前片正帧为 0，提前 6.25 ms 的第 29 样见 6 条交段，包围范围 x119.74–121.71、y−100.22 至 −98.59、z722.87–723.71 mm。前方可射达 3 条，玩家方向为 0。**合样为 1/65**，不能沿用角色原衣样 0/65。右裤早段 5/65 有交，玩家方向为 0。f73 左补边 9 条交段、前后片 69 条，玩家方向均为 0。整个区间左后补边 14 点、内衬对后片 39 点有玩家方向可达交线。请角色按 R087、S030 和 P068 查白边、后补边与裁片，TA 保留内层随动和当前手路。
- `wear_focus.py` 在单独换入已核 35 包 UE08 后使用 Wear05/Step30.log 原相机、角色朝向和 FCircleStep 相位。零基 72–79 用 CircleL066，315–326 用 CircleL108，按投影横向 83.9329° 和腰部放大 30° 双拍 80 张。平移至隔离地图空位，和实际客户端原片有光照、IK 和遮挡差异。Zoom_076、315、323 的右衩黑白碎边两版仍有，玩家视角弱于近看。交主美判断。带尾颜色未通过本次几何处理更改。
- 样灯原件在 `Saved/TA10/BWear/Wear/BenchReference`，B03f 的 54 张完整解码，Up 为 NeckProbe 相位 0.25、Down 为 0.75。待两区同源贴图和材质接口。请不要把样灯、局部 UV 排版、03e 或旧对照算作试烘通过。
