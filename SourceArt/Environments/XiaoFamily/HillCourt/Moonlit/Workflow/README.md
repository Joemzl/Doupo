# AGE Studio / Genesis → Moonlit 离线交接

从仓库根目录运行，需 Python 3.12 和 NumPy。只读本地输入，不执行工作流、生成脚本或 UE。失败返回非零，先看报错中的节点或锚点。

```powershell
$w = "SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/Workflow"
python -X utf8 -B "$w/check.py"
```

## 输入与复用边界

- [清单](inputs.json) 使用 UE 厘米，允许误差 0.05 cm。原始 [portable](../../../ART10/HillCourt.glb) 的 glTF 米坐标按 (X,Z,Y) × 100 转换。若走 [ENV-01](../../../../../../Handoff/ENV01/README.md) 的 Blender 世界坐标则用 (X,−Y,Z) × 100，不能叠加。工作流只查[本地定义](../../../ART10/AGE.workflow.json)的输入、Genesis 提示与节点连线，无法据此证明服务可用或导出来源。
- [geometry.py](../geometry.py) 的 landscape 只取三岩实际顶点变换后的世界包围盒，重新切面。按 [CL-11](../CL-11.md) 固定左、中、右顺序，保留埋深。圆场与桩只沿用尺寸，floor、target 本地重建。原导出灯光、材质与 Timber 均不挂入地图。树木、院落、月色由本地脚本制作，[textures.py](../textures.py) 另用 ART25 远山绘景。
- [GD-06](../../../../../../docs/design/GD-06.md) 胶囊是玩法输入，GLB 中无玩家。脚底 (0,350,0)，中心高 90，半径 40，朝 −Y。原桩底心 (−32,−52,0)，仅烘焙桩需平移 (+32,−148,0)。新靶底心归零，正面 +Y，直接放 (0,−200,0)，拉至 (0,130,0)。脚本交叉检查 [capture.py](../capture.py) 出生与靶位、历史 Blender 包围盒和环境审计。靶正面是清单约定，需实机看红结。

## 新导出接入

1. 独立场景名与请求 ID，保留 Genesis 源、工作流定义、portable GLB。复制清单到新输入目录，按清单所在目录填写两条相对路径和工作流 ID。执行 `python -X utf8 -B "$w/check.py" "新目录/inputs.json"`。只适用同布局五网格，额外布景另存。若层级、节点顺序或 TRS 改变，先调整导出或独立适配读取器。新尺寸先核设计，勿仅改预期值消除报错。
2. 检查通过不会切换生成源。另获制作授权后在独立副本对齐 geometry.py 的 ART10 路径，沿用[制作步骤](../README.md)及 readback.py、build.py，使用干净的暂存工程避免复用旧网格。检查新包的碰撞、材质与枢轴。客户端恒等流载 L_Moonlit，单独生成一个活动靶，负责胶囊和简化阻挡。
3. 按 [R6 实例](../Review/R6/README.md) 复拍三岩绕镜和 Audit 11，观察靶前、画面边缘和贴树缩臂。离线检查不覆盖最终岩面、植被、碰撞外扩或运行时遮挡。

## 本次核对

基准 f4fcd61。原输入通过。12 m 圆场厚 24 cm，顶面 Z=0。三岩中心、全长符合清单，距离 X ±150、Y −250 至 450 牵引带后沿的最小 Y 差为 5.65 cm。人靶中心距 550 → 220 cm。内存反例均拒绝，分别为工作流缺 scene、中岩缺名、缺胶囊中心、圆场 X 加倍、原桩 Y 反号、中岩及预期同步向 +Y 移 100 cm。未启动云端或引擎。
