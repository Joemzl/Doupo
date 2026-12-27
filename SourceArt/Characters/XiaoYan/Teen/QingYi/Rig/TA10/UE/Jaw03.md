# 萧炎 · 少年期 · 青衣 | 正式烘焙前颏下法线

PM-28 第一章 1-3。角色岗取 TA-10 树 Tools/TechArt/TA10/jaw03.py 与同级 jaw03.json，后者 SHA-256 为 a41db90f5b00dfd6cb94357e12593b1341bafdd9ac95e39b435e59c00314b7a2。**在锁形 UV04 或复排副本上应用一次**。保留面角和点顺序，UV 可重排。不要在成品导入时再次应用。TA 不再另加同一法线偏移。

```python
from pathlib import Path
import runpy
# tools 指上述两文件所在目录，head 为原局部坐标的 QY_Head_H35
ids, drift = runpy.run_path(str(Path(tools)/"jaw03.py"))["patch"](head.data)
```

仅修改 QY_Head_H35 的局部空间分裂法线。补丁按原 loop 索引写 525 点关联的 3149 个角，窗为锁形毫米坐标 |x| < 30、y < −45、1454 < z < 1499。签名核点位与面角顺序。一次标记为 mesh 自定义属性 TA10_Jaw03=v1，无形态键新增或改名，不动 Blink、八 Look、Fist、权重、UV、耳下和绳。对照来自 P1 后、Zone02 局部移动前的着色方向，**不回退坐标**。防止重复执行，不再叠 belt_preview 的下颌法线混合。UV04 试验窗外重编码最大向量差 0.000583 以内。

UV 定版后在源副本保留 Atlas04 为唯一 UV0，再对整件头重算 MikkTSpace，更新该件 Frames 的 normal、tangent 与 bitangent_sign。改排岛的其他件也须完整重算并查零切线、符号、接缝。新切线基底下重烘切线空间 Normal，+Y 源仅在 UE 翻绿一次。不要把阴影或补光涂入原色。若拓扑或点序变化，签名不合即停，交 TA 重映射。

同灯原图在 TA-10 树 Saved/TA10/BWear/Wear/ 的 Bake03UE08 和 Bake03Jaw 下。对照 Mip0、Mip3、Mip4 各自 Down2_lit.png、Up0_lit.png 和 Up1_lit.png。同颏下窗口相对 B03f 的 RGB 平均绝对差从 11.50/11.52/11.52 降至 4.70/4.66/4.67，低头灰带明显收敛。此处是同贴图对照，更新正式切线与贴图后还需重看抬头碎亮、低头右颈绳根和耳下。
