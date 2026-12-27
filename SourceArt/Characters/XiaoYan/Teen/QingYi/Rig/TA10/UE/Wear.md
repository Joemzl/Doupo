# PM-28 萧炎 · 少年期 · 青衣 | 试穿 B 联调

第一章 1-3 试用，接手 CL-12、动作、角色、主美和制作人。只在隔离工程按 [Wear.json](Wear.json) 的 packages 核三个增量。压缩回读、蒙皮复算通过，离屏成像与客户端 PIE 分开验收。

## 装配

- 从本目录 Content 保留相对路径复制。根为 /Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/。FitB_v01/SK_QY_FitB 配同目录 A_QY_RunStart、A_QY_Run，独立 Swing 18°，不要叠加 CloseArm，收步沿用 A。B 的 DodgeBack、DodgeBackSettle、Jump 和三条 Arc*_066 保持前次版本。FitA_v01 原 79 包不覆盖，沿用 SK_QY_FitA_Skeleton、M_FitA_Head/Cloth/Detail、T_FitA_Head/Cloth、其余动作与接触链。旧网格只对照。QY_01，22 骨，+X 前，Z 上，脚底 0 cm，沿用 A 的胶囊底挂接与出生 Idle，位移只由程序提供。禁把服装驱动用于命中。
- CL-12 5383206 的 TrainingScene.cpp 试装目前固定 A 网格。试验需单独选 B 网格、前跑和起跑，校验骨架与 13/37 样本，其他路径按上条。TrainingPose.cpp 保留 Fist_L/R、Blink [0,1] 和 Look00/01/02/10/11/12/21/22 原有符号与范围。每帧先给这些值，再在 TrainingPawn.cpp 的 Instance->Sample、TickAnimation、RefreshBoneTransforms 之后立即在游戏线程调用 [QYFitB::Apply(*Body)](QYFitB.h)，返回 false 停试并报告。若另有组件自动求值，务必在最后一次骨姿刷新后同帧调用，避免覆盖。无需注册骨架曲线，不用时间轴第二套相位。
- 39 个键中 28 个由头文件统一写入。髋相对骨盆带动双侧前后摆、展腿和 HemDrop/HemFold，左腕负责 Pass_L，头相对胸驱动领口，握拳值同时驱动 25/50/75% 三个残差。不要叠 Test、Preview 或再加衣物位移。未测完所有转向、极端俯仰、真机性能与打包，首导有 FBX 绑定姿势重建警告，重开读回与首次保存一致。三槽是首绑临材。
- 修缝后 0–1.3 s 每 1/120 s 含两端共 157 样，压缩骨姿回代预导出网格。前跑原臂 34，16° 在 i77–79 左补边、88–93 左尾共 9，18° 为 0。左、右、后跑同相各 73 样，线性增、减与半混共 657 样均未检出左掌五指与十件交叠。此为 UE 压缩姿态离线复算，客户端实时混合另验。50 对带根全键锁定，随腰封同权。f69 尾裤仍有交，内衬搭接仍在，需审侧后近景。

## 正式入口限制

正式资产尚未发布。普通入口直接用 /Game/Doupo/Characters/XiaoYan/Teen/QingYi/SK_XiaoYan_Teen_QingYi。最终 Skeleton、三槽材质和纹理必须重新建在同根，按 TrainingScene 的 A_QY_ + EMove 名称、11 个附加段与 Arc 档位直接加载，选定版本同名唯一。接触数据及骨架引用也要移出试用链。当前 CL-12 的 Trial、M1C3、M1Arc、M1Yield66 路径只供试件，正式不能依赖这些开关、Saved 挂载、Trials、重定向或缺件回落 Idle。需在主地图冷启和 Cook 查依赖闭包，缺件或不匹配明确报错。终拓扑重新验证 39 键、调用顺序、身体和手面点序、接触与腰线，未核前不挪用试包。
