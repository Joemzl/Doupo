# 萧家后山 1-3 · 月下独练 · ENV-03 UE01 空间首包

场景美术交客户端、TA、主美。基于 c292ab2，原生与 portable 见 SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03 下 A01.md（1e82f7a）。依据 GD-08、CL-12、C 稿和 ART-27 03116a6。此版先测空间，材质与夜景待精修。

## 接入和实测

- Content 下 Moonlit 全部 29 包一起同步。流送 /Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit，世界变换为零，无玩家、出生、静态靶或模板。11 个静态组件均 NoCollision，所有网格清空简单体并用简单体代复杂体。客户端保留唯一逻辑地面、三岩、边界及移动判定。三盏可动定向光仅 Moon 投影且前向优先级 1，另两盏 0。全域手动曝光，勿重复加主光。
- 同目录 SM_TrainingTarget 使用默认 M_TrainingTarget，无需替材质或缩放。去除 A01 预览位移，底心 Z0，绳面朝 +Y，红结偏 +X/+Y。总高 160、最大半径 26 cm，原八圈连续绳 Z88.001–119.991、R26，芯木 R20，自 Z10 起。双座中心 X±15，每条 8×34×10，桥 30×14×8，桥心 Z6。前缘与红结不扩大逻辑体。原 50,036 面去纤维 32,800，绳体 12,840 → 4,280，保留真实凹位，纤维转材质，合计 8,676 面。
- [独立重开](audit.json) UE 5.8.4 NullRHI 通过，读回零错零警告。逐件比 LOD0 面数、包围盒（容差 0.05 cm）、材质槽、光和碰撞，临时靶在 Y−200 → 130 → −200 后销毁不保存。初导 Interchange 未随 GLB 导入材质，脚本给每件绑定本地新材质。尚未验证 GPU 编译、阴影、抗锯齿、角色遮挡、PIE 或帧耗。
- [空间记录](space.txt) 前半复用原请求与 space.py，+40 仅应用于旧 2578558 一次。old_hit 和 CL box 为历史盒对照，开头 pending 指原布局。末段独立验证导出实物。L/C/R 中心 (−280,−315)/(−50,−390)/(260,−325)，峰 112/164/88。原越界 3.08/0.60/1.76 cm，按轮廓内收 162/50/178 个顶点实例，复测均小于 0.001 cm。R546 玩家中心环行扣 40 后最小余量 13.53 cm。左中缝 58.19 仅靶可穿，中右缝 111.46 两者可穿。中央 X±150、Y−250…450 对岩净距大于 40，半径 600、Z0…270 圆柱除三岩无其他正高装饰侵入，内缘草已外推。空中及绕行均为几何验算，实际跳跃、扫掠和牵引截停交客户端。
- 1920×1080，水平 68° 自由机，A/B220 眼点 (45,815.742,286.123)，B170 的 Y=765.742。绳心投影见记录。锁定、六向环绕和实拍待 GPU 窗口。

## A01 刀口对照与复跑

原双层圆场去圆盘上盖 142 面、去顶色层退化面 220，保留 30,580 面唯一顶面，Z0，半径 600。七项转换告警按交付侧处理。AO 不随包，暂用顶色压暗。碰撞按分工留空。两项 MaterialX 降级用本地材质重建。色调映射、脚本与流送由 UE 另接。月色截断另建自发光增益 5.6。快照不当运行状态，保留原工程。原刀切山脊、场边落差、暗树和屋群仍需同机位比对。

在专树根用 Python（NumPy、Pillow、OpenCV）运行 Tools/Environment/ENV03/prepare.py 和 verify.py，导入源在 Moonlit/UE01，manifest.json 记录各件米制范围及修复。空白内容工程放 Saved/ENV03/StageB/Stage.uproject，启用 PythonScriptPlugin 和 EditorScriptingUtilities。用 UnrealEditor-Cmd 依次独立启动两次，参数 -unattended -nop4 -NoSound -NullRHI -NoShaderCompile -run=pythonscript -script=脚本绝对路径，先 build.py 再 audit.py。检查 ENV03 VERIFIED、audit.json 并比对 Content 同名包。勿对已有工程执行构建。
