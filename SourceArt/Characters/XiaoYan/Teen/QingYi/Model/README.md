# ART-26 · 萧炎 · 少年期 · 青衣 · TA-09 交接

**当前 UE 试制用 [v04](V04/README.md)**，核对[绑定、材质与动作版本](../Rig/README.md)。[v03](V03/README.md) 保留作对照。以下记录为 [v02 双拳与闭眼](XiaoYan_Teen_QingYi_v02.blend)，见[三档预览](Morphs.png)及文末检查记录。

## 联调 v01

[可编辑 Blender 源文件](XiaoYan_Teen_QingYi_v01.blend) 已释放给 TA-09，按 QY_01 试绑。由角色美术依据[用户确认的青衣原图](../Concept/XiaoYan_Teen_QingYi_Concept_v01.png)用 Blender 5.3 本地脚本独立建模，无云端生成、外部贴图或旧版资产。侧面和分层深度按正背与斜面推定。

[正面](Front.png) · [背面](Back.png) · [侧面](Side.png) · [脸部](Portrait.png) · [左 38°](Left.png) · [右 38°](Right.png)

- 米制 Z 上，−Y 前，+X 为角色左，脚底原点，A 姿约 30°。114 个实体分件，26,572 点，52,696 三角面，含发高 1.75024 m。16 种共享常色。每个对象的 bone 是绑定提示，连续关节需 TA 插值，未写最终权重。衣摆、带尾属 pelvis，古戒和绳属 spine_02。
- [重开检查](audit.json) 中 parts 为骨名、材质、三角数。materials 含 sRGB 色值、线性 RGB 和粗糙度。眼白、虹膜和浅蓝高光在 Blender 有 0.35 倍同色自发光，UE 可按夜景调整。建议 TA 合批后用顶点色，保留瞳孔、眼白与头发色差。
- 按 create-game-assets 检查比例、轮廓、枢轴、对象变换、法线方向、非流形边、退化三角形、材质及分件。静态分件有意搭接，未逐对排除相交。样件使用常色，无 UV 展开与烘焙。正式拓扑、眼睑闭合、转视、指骨、LOD、碰撞与实机开销未验。TA 重点复核肩肘、下摆抬膝、带尾随腿、低头古戒及挥拳接触。
- 本目录用 Blender 后台参数 `-b --factory-startup -t 8 -P build.py -P preview.py` 重建并同光渲染。请在工作副本执行，脚本会重建同名输出。预览不含引擎灯光。
## V02 · 材质与封口修正，保留作对照

[精修源文件](V02/XiaoYan_Teen_QingYi_v02.blend) · [脸部](V02/Portrait.png) · [左](V02/Left.png) · [右](V02/Right.png) · [全身](V02/Front.png) · [背](V02/Back.png) · [侧](V02/Side.png) · [线性 RGB 与粗糙度](V02/materials.json)

首版 f20d26b 维持原样。基于首版在发束分面分配深蓝和钢蓝，调整肩线、后发、立领、绳结、衣褶与带尾。按面读取 material_index 后转顶点色。V02 保留全部 114 个分件、顶点顺序、骨名、三角总数。Peplum 底盖与 SashChevron 两端拆分大面，面索引仅这两件改变。重开逐件 BVH 排除共享顶点后，首版分别为 9、5 对自交，V02 各件均为 0。非流形边和退化三角形均为 0。未排除跨件相交，肩部、腰带与抬膝需动态检查。V02 已释放，尚未写入握拳与闭眼。

在本目录后台运行 Blender 参数 -b --factory-startup -P refine.py -P check.py -P preview.py，读取 v01 重建 V02 和六张同光预览。检查输出依次为非流形边、退化三角、顶点和三角总数，随后为自交对数。
## TA-09 最终接手 · V02 含三键

**请取本目录根下的 [XiaoYan_Teen_QingYi_v02.blend](XiaoYan_Teen_QingYi_v02.blend)**。V02 子目录保留 6b19ac1 纯材质版，供比对。三键版 SHA-256 为 3FFE17CDE0E8DEC3B24DF046D7651602D27876368A1C9F321EB4D8B2AA1B1731。已释放给 TA，角色美术不再写入。

![按列为 0、0.5、1，按行为人物左拳、右拳、双眼](Morphs.png)

Fist_L 对应人物自身左侧 +X，Fist_R 对应右侧 −X。每边各 6 件 694 点，拳峰向前、拇指外扣。Blink 覆盖 18 件 2,980 点，闭眼时眼球细节退入面部，保留睫毛弧。按[分件表](morph_parts.json)合并同名键。三键相对 Basis，无驱动，默认均为 0。

Blender 5.3 后台依次 -P morph.py -P morph_check.py -P morph_preview.py。重开对照纯材质版，逐件坐标、面角索引、对象矩阵、骨名均相同。每个带键分件在 0 至 1 每 0.1 一档用 BVH 排除共顶点后未检出内部自交。全开、半程、满值完成静帧预览。分件接触处有搭接，半握时指尖会收窄，掌指交界仍可见接缝。未测试 UE 合批后法线、眼睑侧视、出拳触靶、打断归零与手部近景。TA 复核导入与三键独立驱动，动作及客户端复核拳峰与判定时序，主美及制作人审阅最终镜头。
