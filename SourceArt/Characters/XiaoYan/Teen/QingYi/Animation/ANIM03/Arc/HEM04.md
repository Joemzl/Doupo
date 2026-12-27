# Hem04 双腕 · PM-28 联测源已释放

萧炎 · 少年期 · 青衣，第一章 1-3。**优先仅取 [Hem04Twelve.blend](Hem04Twelve.blend)**，SHA256 2f91352af6338f8806ad90cd3e81076b90b5a7af76cdf23c0f9343e088304b48。交 TA-10 压缩复核、ART-29 与主美看形，再由 CL-12 同版替换试穿。两个 Action A_QY_RunHem04 → Run（0.6 秒 37 样）、A_QY_RunStopHem04 → RunStop（0.2 秒 13 样）。均从帧 1、60 Hz、QY_01 根恒等。RunStart 仍取 Swing.blend 的 RunStartClear，右臂在该段增量为零。保持 Swing 左 18°、速度、握拳和其他所有骨。**只在右 12° 压缩或混合复验不通过时单独试 [Hem04Arm.blend](Hem04Arm.blend) 右 14°**，段名相同，不能同时装载，不能再叠 TA 诊断摆臂。

服装同版只用 307af89 基件、TA wear_seam.py e9d9fbf9 的 soft→relief 一次、ART-29 aad7aaf Hem04 六键整键替换。不要再加 TA P1 change、adjust 或额外 Spread_R。不能把此曲线用于旧衣或 P1。TA 的 BWear/both.json 92ed4299 对 157 点原件双手 L/R 为 0/60，P1 为 0/62，P1 + 26° 为 0/0。P1 只是旧对照。Hem04 本地重测只换六键不调右臂 157 点仍有 46 点右手交。需要右臂随动，不能只改布。

- [12° 双手回读](hem04twelve.csv) 与 [14° 双手回读](hem04arm.csv) 均测起跑、循环、停步 157 点及左、右、退跑同相升降权和半混 3×3×73 点，双掌、十指、双袖口、双前臂对前后摆、左补边、后补边、尾、内衬、腰封、上衣、双裤与头 11 件全部零。50 对带根逐姿检查。左臂与 Swing 逐骨比对不动，唯一变化 upperarm_r，沿骨盆前轴反向开臂。
- [先期过早收腕试验](hem04scan.csv) 右 12/14/16° 分别仍有 12/7/2 点相交。正式试段延长保护窗到右摆相位 282 ms，再平滑收至 425 ms。RunStop 从循环零点的同角度在 67 ms 内撤掉增量，避免停步末段外张。未动原双手平衡姿。
- Blender CPU 复核沿 [STEP.md](STEP.md)。在 Saved/Anim03/TrialB 补入 wear_seam.py、wear_p1.py、角色岗 falloff.csv、Front.npz 和 hem_right.py。依次 arm04.py、armtest.py，各加 -- --twelve 为首选，不加为 14° 对照。[hem04.py](hem04.py) 为试穿装配与早收反例。原 UE 压缩包和正式材质未在动作树修改或验收。
- [首选 12° 原速双角度](Hem04Run.mp4) 零基 0 对 Wear2 f65。按 f65–83 走、f84 停的 30 Hz 节奏及 60 Hz 对应重放，75 ms 局部过渡。[12°](wrist12.csv) 与 [14°](wristframes.csv) 各 81 姿，两手四项均零。右腕最外位置在原收步平衡段，约 437 mm，与未加右臂一致；TA 诊断 26° 约 486 mm。此片为局部摆臂试穿，未加世界位移或脚底限位。f74–79 右手离前片，f80–81 白边随左膝抬起，侧后角能见带尾扫向前、左衩口暗面短暂变窄。仅核动作，布层是否穿透、f678 和成品材质交角色及主美复看。hemfilm.py 同样加 -- --twelve，按 hemwear12_%03d.png 编 30 Hz。
