# 萧炎 · 少年期 · 青衣 | Body04 锁形与独立装配

第一章 1-3，PM-28。ART-29 cb020d9 形体锁定。**本次冷读为独立工程演练，禁止从这里迁移正式包。** 三槽只查槽名，未装正式材质。主关入口仍等局部实烘、正式图集与客户端联测。

## QA-02 和 CL-12 取数

- 相对本树的公开清单为 `SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Body04.json`，见[同版读数](Body04.json)。原始回读为 `Saved/TA10/Assembly04/QYTest/cold.json`。以该 QYTest 为工程根核每个包。原始回读为清单的子集，勿拿旧的 57 条表、Stage4 计划表或试穿 A/B 日志代替。无须追加运行日志或重签启动参数。
- 正式交接沿用公开清单字段，另交 `UE/Release.json`，stage 为 release。当前 schema 为 TA10.1，stage 为 rehearsal。root 含末尾斜线，mesh、skeleton、clips 键均为短名。root + 短名即包名，后接点和短名为对象路径。bones 按引擎骨序，morphs 按集合核 39 个，slots 为三槽实序。clips 每段 sampled_keys 为 AnimationLibrary 直接回读，含首尾，ue_s 为资产时长，source_s 为程序时钟，read_times 含子帧，peak_cm 为源采样点最大骨点差。勿将 0.28 秒改成 17/60 秒玩法时长。
- packages 以短名索引主包字节 SHA-256，package_paths 同键给工程相对路径。先判字段完整、版本为演练或正式，再比[约定的 63 名](Stage4.json)、22 骨顺序和 39 键。分列旧表或异名、引用 Trials/Saved、主包找不到、摘要不符、字段缺失。发布检查不得放过 rehearsal。逐段验证指向同一 Skeleton。此处 65 包为 SK、Skeleton 和 63 个序列，材质依赖须在成品另核。
- 新工程仅复制网格 FBX 与 63 条动画 FBX，无试穿包和测试片。UE 5.8.4 首导原始姿态和新进程压缩姿态各读一遍，65 包字节未变。4 条 FBX 绑定姿势警告涉及矩阵和变形器，导入器重建成功，冷读零警告。资产注册表仅见同目录主包、引擎、脚本和 ACL 骨骼与曲线压缩设置。首轮检查因漏列 ACL 被拦截，补两项精确路径后重跑。合计 2393 采样键、3087 时刻，根位移 0，源关键帧骨点峰差 0.08458 cm（Arc2_105）。横起过渡另候动作及 CL 定版。

## 绑定与复测

1. 读取本树 `Saved/TA10/Body04/Body04_bound.blend` 的 TA10_Body04 集合。空场冷读为 63 件加 Armature，155148 点、300426 三角，QY_01 22 骨，39 个形态名、含 Basis 共 250 个分件键块。形态全零、骨姿恒等、无动作，63 件各指向同一骨架。用 body04.py 独立读源并与 [B03f](Wear03f.md) 单次顺序重建比较，逐件点序、面角、全键和按名权重一致。保留[靴口映射与前掌](Boot04.md)，右衩只应用一次 Seam04，1691 点、3268 面，最大移动 26.417 mm。禁止二次叠 P1、带尾和半拳。
2. body04_hands.py 冷开绑定副本。手骨局部厘米坐标到小数点后五位，左右掌及十指满握共 9462 三角，分组、三角序和坐标与 [C3](Hand02.md) 一致。古戒排除。066 用 Yield，其余档 Fixed。此轮没有替代游戏侧混合、碰撞或打断验收。
3. body04_motion.py 用本次真实网格新骨架的压缩姿态再次回代。后摆修前后每时刻对每件相交对数相同。握度 0.58 下双掌十指和双裤对后摆均零。左带尾、前摆各 3087 时刻、左内衬 2059 时刻存在原有搭接，不等于画面穿出。未验全部部件两两组合或游戏混合。UE08 试穿近绕看 `Saved/TA10/BWear/Wear/FocusBody04/` 的 f 和 Body04 两组 Player、Zoom，072–079 和 315–326。右衩大块黑边收回，白边仍有细锯齿，UV 后复查。
4. 工具均在 Tools/TechArt/TA10。沿用 Wear03f 五开关，先备 Boot04，再 Blender 5.3 工厂后台离线依次跑 body04.py、body04_hands.py。TA10_BODY04=1、TA10_SKIN=FaceP1 跑 wear_skin.py 产三槽 FBX，独立试穿工程 wear_ue.py 导入和重开。stage4.py 校 12 个源，TA10_STAGE 指向本树新 Saved/TA10/Stage4/QYTest，用 Blender 跑 stage4_probe.py 产动作 FBX。TA10_ASSEMBLY=1 且 TA10_STAGE 改为新 Assembly04/QYTest，CPython 跑同脚本装配，固定已核 FBX 摘要。重新导出须独立复核新版摘要。TA10_STAGE_ENGINE=1 在该工程执行两次 UE NullRHI PythonScript，保留 ASSEMBLY=1 用 Blender 跑 body04_motion.py，再以 CPython 跑 body04_report.py。输出 Body04/proof.json。旧目录不得覆盖。
