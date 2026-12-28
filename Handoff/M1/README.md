# M1 · 萧家后山修炼

**主关集成中，尚未完成同版验收。** 第一章第一关「乌坦城」1-3，`level/ch01-lv01-wutan`，启动基线 `eb4c084`。主美的[确认稿、试绑与空间对照](Art/README.md)和两条美术流程可先复核。**工程内旧版青衣头部近景未通过。** 主美与制作人已撤回原静态审形结论，见[用户反馈和复盘](../../docs/project/PROGRESS_LOG.md#pm28-face)。后颈单项修色和技术读回结果仍保留。新版 [ART-30 静态精修记录](../../docs/project/PROGRESS_LOG.md#art30-face)单列，绑定、动作与 UE 尚未验证。后山 36 个环境包已合入。下方各次试装分别标明适用范围，正式结论以完成回归的候选为准。

## 主工程入口

1. Windows 使用 UE 5.8.4。按[客户端说明](../../docs/engineering/README.md)完成编辑器构建，打开 [Doupo.uproject](../../Doupo.uproject) 进入 [L_Training](../../Content/Doupo/Maps/L_Training.umap)。默认关卡路径为 `/Game/Doupo/Maps/L_Training`。
2. 在当前视口点 Play，必要时点一下游戏画面使视口接收键鼠。第一次建议只看游戏内提示，完成或卡住后再看下面的操作表。
3. 不需要打开试装工程、安装测试插件或输入控制台命令。不要在试装目录里启动普通试玩。

<details>
<summary>查看按键与复练方法</summary>

| 动作 | 默认键鼠 |
| --- | --- |
| 移动、转向 | W / A / S / D 移动，鼠标转镜头 |
| 锁定或解除 | Tab 或鼠标中键 |
| 普攻 | 鼠标左键，每次打中后再点，连续三段 |
| 闪避、后撤 | 空格配合方向。面对木桩按住 S 再按空格后撤 |
| 斗技 | 1 吸掌，实际拉近木桩、看到到位提示后按 2 八极崩 |
| 跳跃 | Ctrl。空中可移动、普攻或用斗技，落地再闪避 |
| 模式、复位 | H 切换教学和自由练习。F5 保留模式并重置本轮，教学返回第一步 |

教学中三拳后先做一次闪避。若只走远就提前打出连招，按提示补闪，等两招冷却结束，再拉一次。贴桩时先拉开到 2.2 米外，再在 8 米内正对木桩使用吸掌。近身吸掌即使打中，木桩没有被拉动，也不算这套连招。冷却未结束先等待，斗气不足可出拳回气。自由练习时可从出生位直接试两招，F5 后能再练。

</details>

## 采用版本

- **角色、动作与材质**　[正式青衣网格](../../Content/Doupo/Characters/XiaoYan/Teen/QingYi/SK_XiaoYan_Teen_QingYi.uasset)由 TA 发布，见[交付回执](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.json)和 [74 包摘要](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.sha256)。首发 `bbbf1f0` 采用 CL05，`4cb6215` 固定两份回执换行。现行 `fb9c708` [修订](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/README.md)只换[头部底色](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Nape/README.md)，另 73 包不变。22 骨、39 个形态键、63 段动作、三份材质与六张纹理。可看[同光面部](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_Front.png)、[全身](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Body_Front.png)和[右肩后](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/OverShoulder_R.png)。未采用[后腰及带尾试色](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/CL05P2.md)。
- **地图与木桩**　[月下独练现行 36 包](../ENV03/VeilD/Moonlit.sha256)含独立木桩遮挡材质。活动木桩只生成一份，位置和碰撞归客户端。独立环境工作图用于审美术，试玩进入 L_Training。
- **参数、图标和反馈**　[战斗配置](../../data/combat_params.json) · [玩法、时间与距离](../../docs/design/GD-06.md) · [Niagara 与气痕](../VFX03/B4/README.md)。[技能图标](../../SourceArt/UI/Training/README.md)与[录音及拟音](../../SourceArt/Audio/HillCourt/README.md)沿用原型素材，已随主工程入库。

## 同版复测

按 [M1 验收单](../../docs/qa/M1_ACCEPTANCE.md)和 [GD-06](../../docs/design/GD-06.md#5验收用例与交接)组织。正常编辑器窗口启动 Play 的建场结果、独立编辑器里的自动键鼠、带专用输入的专项与真人体验分别记录。19 项按同一个正式构建逐条核对。

## 复查范围

- 制作人按 [producer.toml](../../.codex/agents/producer.toml) 协调八个原专业对话，各岗按 [AGENTS.md](../../AGENTS.md) 的岗位配置接手。主策划兼 QA，独立审片和异常路径复核另记。按[任务清单](../../docs/project/TASKS.md)查每项基线、产物、交接与复验范围。
- [GD-06 教学与实测用例](../../docs/design/GD-06.md)以本次[配置](../../data/combat_params.json)为准。程序独占角色位移。保留[后闪、起跳选型对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/Review60.mp4)与[动作时点](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/MOTION.md)，上排为前版，下排为本轮选用的 C3。静态受阻按[交接表](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/ADOPT.md)核对。以上为离线试片，实机还要核对触地、撞岩和转招。
- [客户端](../../docs/engineering/CL-12.md)的试穿、固定步采集和[特效首帧复验](../../Tools/VFX/VFX03/P1-FirstDraw.md)用于定位问题。最终候选需在[普通工程入口](../../docs/engineering/README.md)验证，按[主策核对工具](../../Tools/QA/M1/)区分规则推算、试装实机、正常实机和真人操作。

## 两条美术流程的复查入口

按[本轮验收单](../../docs/qa/M1_ACCEPTANCE.md)和[交接规范](../../docs/art/ART_PIPELINE.md)核对。确认稿由用户审核，制作人组织深化、样件与实机复核。人员、技能、返修版本和授权见[进度记录](../../docs/project/PROGRESS_LOG.md)及[决策记录](../../docs/project/DECISIONS.md)。定义、原始交付、下游读回分别保留，复查时使用已有副本。

### 萧炎 · 少年期 · 青衣

[青衣 v01](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) → 主美 [ART-27 正背左右视图](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART27/README.md) `65a8a89` → 角色美术 MagicLomix H3.5 头部与整身分开执行。两次均为个人积分，用户批准的头部和全身额度各 1 次，均已用完。回执均含 `reused=true`、`history_reused=false`、`observed_original_request=true` 和 `job_link=verified`。两次作业均有原始提交记录，复用标记保留。实际扣分与结算状态未知。复查无须再次提交。

| 任务与工坊节点耗时 | 运行 ID、四端口与回执 | 取回、复核和采用 |
| --- | --- | --- |
| ART-28 头部 198.091 秒 | [`0d77dbe5-62aa-43fe-86aa-4bb214702950`](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/Received/manifest.json) | [原件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/Received/original.glb) · [Blender 读回](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/Review/mesh.json)。79,770 三角。主美审形，修刘海与眼眶，采用 [`fbd4881` 修形头](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/Edit02/README.md)，[TA 复查眼睑与转视](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/Head_Edit02.md) |
| ART-29 整身 91.886 秒 | [`efcdb205-19a2-43a9-a772-8130ca0a1fc5`](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Full_v01/Received/manifest.json) | [原件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Full_v01/Received/original.glb) · [Blender 读回](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Full_v01/Review/mesh.json)。239,460 三角。取衣装、体型、腰带与裤靴，原头仅对位。[头身分件与双姿](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/README.md) · [22 骨首绑](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/FitA.md) |

[首版隔离试用包](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/README.md)在源文件目录内，仅供复查 30 段动作及 15 段短打试段。曾检出低头碰领、拇指夹穿和前摆随抬膝翻起，保留[高领前后对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/CollarStudy/Sheet.png)。

下表按问题回查试穿版，原始试件、修形候选与正式引用分别登记。

| 复核部位 | 试穿与修订依据 |
| --- | --- |
| 拳面 | [二版手掌与五指](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Hand02.md) · [三拳九档](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/CL.md) · [66 cm 贴身让拳](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/YIELD.md) · [UE 压缩读回](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Arc.md)。首拳先按 110 cm 初筛，再看实际握拳与桩面。保留 70 cm 对照。 |
| 腰封与前摆 | [领、腰封与补边](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/SurfaceB/README.md) · [腰缝拉伸](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/PreflightB/Seams.md) · [试绑 B 连续形变](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/FitB_motion.md)。[裁片三版](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Hem03/README.md)与[腕路](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/HEM.md)同验。[UE 骨姿](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Wear.md)下左手在 157 点中原有 34 点碰衣，16° 仍有 9 点，18° 在这组及 657 个混合样本中为零。 |
| 双臂与侧衩 | [扩大到双手](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/WearProof/README.md)后右掌指仍有 60/157 点触衣。换[前摆四版](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Hem04/README.md)与[左 18°、右 12°](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/HEM04.md)后，[B02](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Wear02.md)两组采样双侧均未见碰衣。[B03b](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Wear03.md)修右裤，保留[装配顺序](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Assembly03.md)。[前摆五版](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Hem05/README.md)另查抬膝 65 点。 |
| 眼、颈与肩袖 | [眨眼转视](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/WearProof/Eyes.mp4)与[抬低头](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/WearProof/Neck.mp4)保留旧问题。对照[眼周与下颌修形](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/FaceP1/README.md)、[绳根与试排](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Zone02/README.md)及[独立复算](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Zone02.md)。试排只覆盖列出的面号。 |
| 脚步与转招 | [跑停和转跳](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/EDGE.md) · [出拳踏步](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/PUSH.md) · [绕桩](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/ORBIT.md) · [小步](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/STEP.md) · [UE 四段试件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Circle.md) · [首步与场边](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/RIM.md) · [横跑和落地](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/WEAR05.md)。[落地与收步](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/BRIDGE.md) · [自由横起对照](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/ANIM03/Arc/SHIFT.md)。程序控制位移，按实际路程核对脚步。 |
| 整身形体 | 以 [B03f 合样](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Wear03f.md)为可动性基线。[靴口减面](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Boot04/README.md)与[右衩修形](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Body04/README.md)合并为 `cb020d9`，63 个分件、155,148 个顶点与 300,426 个三角。主美核剪影，TA 核手面与动作，制作人据此锁形。未绑定源件和[正式交接约定](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Stage4.md)分开保留。 |
| 材质试验 | [脸颈与肩袖实烘](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake02/README.md)与 [UE 试导](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Bake02.md)用于排查缩小时的串色。旧试件出现形态数据为闭眼、图中仍睁开的错帧。[同步复拍](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Sync04.md)按眼窗像素及复开检查 42 组，眼睑判读使用复拍结果。另见[下颌法线](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Jaw03.md)、[颈根暗点](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Neck03.md)、[带尾暗金试验](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Bake03.md)。 |
| 整身烘焙 | [UV05](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/UV05/README.md) → [TA 冷读](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/UV05.md) → [Bake05](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake05/README.md) `f553785`。[可编辑整身](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake05/Bake05.blend)含下颌修订，禁止叠加。[文件摘要](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Bake05/maps.sha256)列出逐角颜色和两个 2048² 图集。头部与衣装各用底色、切线法线和 ORM，细节槽读逐角颜色。两张独立 AO 只供核验。三槽分别 94,321、151,607 和 54,498 个三角。 |
| 三槽试装 | [CL05](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/CL05.md) `066fb1e` 和[试装清单](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/CL05.sha256)包含网格、骨架、63 段动作、3 份材质与 6 张纹理。用于核验主关加载和未修订的色彩，禁止将 rehearsal 当作正式发布。 |
| 后颈 | [单纹理差分](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/Nape/README.md) `2f80596` 在 Bake05 后替换 Portrait 底色。保留[原版背面](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05/Head_Rear.png)和[修色后](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05Nape/Head_Rear.png)。不要叠加内存试色。 |

### 萧家后山 · 月下独练

[月下独练 C 稿](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png) → 主美 [出生、近身、俯视与木靶设计](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/README.md) → 场景美术 [AGE Genesis 独立工作流](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.workflow.json) `doupo-env03-moonlit-hill-a01` 修订 1。[输入布局](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.request.json) 已含三岩向 +Y 移 40 cm 的调整，不再平移。

个人订阅 OAuth，Genesis 员工身份用于本机工具。[运行 `5fbcc0d6bb597104e613d3e38a4eb02dbd29d9aa68ff2c6deb7df6e3a9f94682`](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.receipt.json) 耗时 667.957 秒。回执记录输入 81,652、缓存读取 1,312,466、缓存创建 0、输出 21,016。仅据回执列用量，未见团队扣费提示。

[原生场景与版本](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/A01.md) · [构建检查](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/build.json) · [独立重开](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/Reopen.png) · [完整导出](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Portable/scenes/scene.gltf) · [Blender 读回](../../SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Review/readback.json)。TA 和客户端独立复核 44 个网格、149,325 三角和 51 材质。采用场地、三岩、林木、远山云带、院落和木靶实物，派生资产保留独立活动靶。[首次空间验证](../../Handoff/ENV03/UE01/README.md) · [全周接缝问题定位](../../Handoff/ENV03/UE03/PM28.md)。

主美[纹理、远山及侧背设计](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/Materials/README.md)用于独立三维图层。场景岗[第六版 106 机位](../ENV03/UE06/Pass6D/README.md)复核接区，保留[背向](../ENV03/UE06/Pass6D/Shots/Turn180.png)和[贴岩](../ENV03/UE06/Pass6D/Shots/RockC.png)。这些画面不含玩家和 HUD。[活动靶实物回读](../ENV03/C3/README.md)区分 4,792 个受击实体三角和 572 个装饰三角，范围与唯一性由客户端另验。

[第八版场景](../ENV03/UE08/README.md)沿用[第七版](../ENV03/UE07/README.md)地形、光照和木靶几何，更新麻绳、木纹、林缘与地表。原 [35 包清单](../ENV03/UE08/Moonlit.sha256)作为基底。现行版本加[木桩遮挡材质](../ENV03/VeilD/README.md)，全新副本按 **[36 包清单](../ENV03/VeilD/Moonlit.sha256)** 装齐 45,390,623 字节。第七版的 26 包差分表缺更新件，曾出现灰地。留样目录内的同名材质不装入 Content。

[独立读回](../ENV03/VeilD/readback.json)确认新增材质只引用 T_Cedar，默认木桩仍为实心。试穿时背向吸掌或贴桩后闪会让木桩重新遮住角色。客户端 `59e7b1b` 保留持续遮挡的淡化，转锁、实际命中、复位恢复原槽。主美、场景、特效和制作人核过两档各 13 轮，详见[进度记录](../../docs/project/PROGRESS_LOG.md)。
