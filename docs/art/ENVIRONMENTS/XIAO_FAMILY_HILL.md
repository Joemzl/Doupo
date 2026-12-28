# 萧家后山 · 修炼场 · 月夜

## 本轮制作 · UE 原生后山

沿用下列五图的视觉意图与玩法尺度。按[项目场景工作流](../ENVIRONMENT_PIPELINE.md)在独立 UE 地图制作完整可探索山林，不另做灰盒。先核实素材来源、许可范围、可再分发条件和外部依赖，再决定能否引入并入库。使用独立源件制作有地势起伏的山径、古树根系、溪潭河床和山下院落，训练区保持平整可用。水深、岸线、落差、植被疏密、地表磨损和建筑落地关系要能经受近看、转身与往返。

[早期验证](../../archive/ART-37-HILL.md)与旧场景已归档。不得调用原工具、复用其工程、脚本、数据、模型、材质、贴图、地图、旧桩或间接衍生件。仅旧画面可供判断差距。核对[资产交接与隔离](../../project/TASKS.md#后山原生重制交接)，在 UE 玩家原帧中按各图用途验收。

## ART-31 · 山腰月夜 B（当前确认稿）

第一章第 1 关 1-3。按[主视角](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/01_Valley.png)验冷月、古树、单桩、远山雾层与山下萧家暖灯。桩绳磨损、土面擦痕和旧树疤要轻微自然，打散规则弧痕。按[布局](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/02_Layout.png)验左侧古树溪潭、中央练功场、右侧草地和来路。按[水边](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/03_Pool.png)验小跌水、浅潭、歇脚石和绕树回场小径，水线留在训练区外。[反向](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/04_Trail.png)只核来路和草地视线，[夜色](../../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART31/05_Lighting.png)只核月光、雾层与院落灯色。

五图共同描述同一片小型可探索山林。直接在正式场景核对尺度、水流坡向、碰撞、视野和[训练净空](../../design/GD-06.md)。按[本轮任务](../../project/TASKS.md)交同版 UE 机位。旧 ART-24 晴昼 B 与本轮无关，原 C「月下独练」及 UE 实物保留作历史对照。

## 后山实装与复验

ART-33 的本地试玩基线为 Veil。以各岗提交和清单为准，工作树路径仅适用于保留这些副本的机器。主工程的默认地图独立管理。新试件不覆盖这份基线。

| 顺序 | 交付 | 检查 |
| --- | --- | --- |
| 1 | ENV-05 `9b7b8fb` 的 Opal 90 包和 RTA-01 `5237afe` 的十包 | 环境 83 件和新桩 7 件分开加载，静态层无玩家、无固定靶。灯光已存入地图 |
| 2 | ENV-05 `5ad530d` 的 Cedar 六件同名网格 | 按 Delta、Rollback 和 Assembled 清单核对，查古树枝根、溪口和弯草 |
| 3 | ENV-05 `8a44a9b` 的 Veil 单件遮挡材质 | 仅替换 M_ElmVeil，重验首次遮挡、淡出、转锁和恢复 |
| 4 | CL-14 `3c7cb0a` 独立入口 | 校验全部 203 包和运行文件。试玩使用当时的 TA-10 青衣与 63 段动作，新绑定与跑姿另交实载证据 |

本机试玩用 `Saved/W/CL-14/Tools/CL14/Play-HillCourt.cmd`，附 `--check` 可只做校验。主美五图对照在 `Saved/Handoff/ART33/index.html`。录像是 1280×720 固定步长，帧耗另测。

## 下一次交接

- 训练区直径 12 米。玩家脚底 (0,350,0)，面谷 −Y，桩底 (0,−200,0)，单位厘米。保留三路往返、溪潭岸线和回访空间。远宅作为远景。
- 复拍出生、来路尽头转身、古树与溪口、草地、桩后淡出与转锁。上版参考帧分别为 15、475、650、856、1160 和 1175。若轨迹或帧率改变，按事件与机位配对。
- 比较远山林线与雾带、院落落坡、土路与草边、浅滩水底和移动反光。保留角色肩背与手脚可读性。探索录像、训练回归、性能与 GC 另附本版证据，按[当前任务](../../project/TASKS.md)交接。
