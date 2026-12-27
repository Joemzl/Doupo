# 萧家后山 UE05 · PM-28 实物精修

场景美术交主美、制作人、客户端、动作与 TA。月下独练 C、ART27 三张材质设计和已有 Genesis A01。基线 065c681，保持 5752e87 的活动桩、三岩实物、原点与判定边界。地图仍为 /Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit，零变换流送，无常驻靶、玩家、默认逻辑碰撞或第二套曝光。

## 构图对照

- [A](Shots/A.png) · [A 锁定](Shots/A_lock.png) · [B220](Shots/B220.png) · [B220 锁定](Shots/B220_lock.png) · [B170](Shots/B170.png) · [B170 锁定](Shots/B170_lock.png) · [反向](Shots/Orbit180.png) · [侧视](Shots/Side.png) · [低眼位](Shots/EdgeLow.png)
- [Wide](Shots/Wide.png) / [锁定](Shots/Wide_lock.png) 增加 16:9 水平 84°、肩偏 85 cm、支点 170 cm，臂长自由 480、锁定 580。出生木靶轴线投影高 161.68 / 146.68 px。
- [Short](Shots/Short.png) / [锁定](Shots/Short_lock.png) 同为 84°、肩偏 85 cm，支点 140 cm，臂长自由 430、锁定 485。出生靶高 172.51 / 161.81 px。相对 Wide，短臂低支点让桩顶上移约 40 px，锁定画面纵向占比也略大。肩背分离和 HUD 空间以 CL 最终投影和青衣实测为准，未改项目相机。
- 原 27 个机位与 17 帧接缝局部眼位完全保留，水平 68°。另 4 个眼位只用于对照。[坐标和视场](Shots/eyes.json)、[各帧哈希](pixels.json)、[暖窗与投影测量](visibility.txt)。全部 1920×1080 引擎原帧，无玩家、HUD 或后期拼贴。锁定注视靶上 100，固定机位不模拟探障和跟随。

## 资产与光照

- A01 三层网格与云带仍按真实距离分层，保留天穹周期和越顶约束。中近层下压局部山鞍，新增 SM_Grove 林梢 8,268 面。使用 ART27 苔岩内纹与林坡笔触按深度配比，雾色沿各实体山谷局部起伏，保留暗部和透亮。月牙与天空不变。
- 老树补横向老根、青苔与侧枝，按朝向区分边光，竹叶收窄。院落从五组收至三组，前置暗树遮底，后组低反差。地面加暖灰砂岩、细裂与叶片，裂缝落叶仅入材质，Z0 仍一层。三岩更新斜向纹样，不动 SM_Crags。三盏定向光 3.85 / 2.24 / 2.63，Moon 唯一前向优先级 1、唯一投影，手动曝光偏移 0。
- [20 个保留包](frozen.json) 含 5752e87 的 SM_TrainingTarget、M_TrainingTarget、T_Cedar 与 SM_Crags，逐件按 Git LFS 原哈希检查。红结、桩径 52、高 160、绳面和滑座保持不变。总计 33 包 49,039,361 字节。13 个网格 295,229 三角面，新增林梢独立组件与材质。请完整同步新包。
- [净空与接边](space.txt) · [UE 读回](audit.json) · [投影与原帧接缝](seam.txt)。空工程导入几何时有未带材质提示，绑定真实材质并回装保留包后，NullRHI 独立进程重开零错零警告。D3D12 SM5 初始化期仍见 AutomationTest Condition failed，未见材质编译和 Python 异常。静帧不能替代运动 AA、真实性能与集成验收。

## 量测与待验

出生 68° 同一窗口测得暖窗亮像素 2422 → 904，左上区域中位亮度 28.15 → 37.48，地面中位 125.20 → 127.62。窗口与色阈见 visibility.py，和主美口径分开记录。A 靶后中层边界上下各 3 px 的亮差中位数由 69.31 降至 14.47。Orbit180 接缝附近最大相邻列亮度跳变中位数 0.142；六正面与补充四机位无中层越顶报警。侧后雾形有些位置仍连续，近看树根转折和局部叶片硬边可辨。交主美按原图复验，运动中枝叶稳定性、青衣和 HUD、相机最终选择交客户端与 TA，未跑性能压力测试。

## 复跑

沿 [UE04 方法](../UE04/README.md)，使用本版 Tools/Environment/ENV03 和空白 Pass5。prepare.py 后运行 details.py，UE 独立进程 build.py，回到系统 Python 执行 pin.py Pass5，再运行 UE audit.py。pin.py 以 065c681 和 5752e87 的原包为基线，重建时保留原本地 Content。获 GPU 窗口运行 shots.py 后，将 Shots 原帧和 eyes.json 同步至本目录。用 compare.py、seam_audit.py --ue05 和 visibility.py 复核。
