# ART-26 · 萧炎 · 少年期 · 青衣 · v04 局部对照

角色美术已释放 [v04 源文件](XiaoYan_Teen_QingYi_v04.blend)，待制作人通知 TA。可直接回到 [v03](../V03/XiaoYan_Teen_QingYi_v03.blend)。本地 Blender 5.3 读取 v03 制作，造型依据为[用户青衣原图](../../Concept/XiaoYan_Teen_QingYi_Concept_v01.png)，问题定位用 PM-15 的 R8/Audit-60/Audit/M1_16_BlinkOpen.png。未使用其他资产或云端生成。

## 同光对照，左 v03，右 v04

![正面近景](Compare_Face.png)

[斜侧](Compare_Turn.png) · [正面中景](Compare_Mid.png) · [背面](Compare_Back.png) · [闭眼](Compare_Blink.png) · [握拳](Compare_Fist.png)

同一套冷色灯光、镜头和曝光，禁用原材质自发光，模拟顶点色接入后的明暗。近景刘海亮面更接近原画，暗部发束更容易区分。外发梢局部平顺，保留整体轮廓。稍抬眉头，放轻下睫线，调整蓝色虹膜渐变。用胸前已有顶点形成浅锁骨折面，分开领缘明暗。保留古戒、服装和背部布褶。背面收益小于正面，亮面近看仍有折线，颈胸交界还有轻微色差。

## 验证和接入

按 create-game-assets 检查比例、方向、轮廓、材质、面索引和形变。见[重开结果及两版校验值](validation.json)。114 件、26,572 点、52,696 个三角面，脚底 0，含发高 1.75024 m。对象名、矩阵、骨名、面索引以及带键分件的 Basis 和目标坐标逐项一致。三键默认 0，0 至 1 每 0.1 一档复测无分件内部自交，排除共顶点面。非流形边及退化三角均为 0。Blink 满值正面未见虹膜外露，拳形保持。未逐帧检查跨件穿插。

建议 TA 沿用 v03 骨架、权重、三键及按面转顶点色流程，常色色值从 80 增至 102。请用 R8 同机位和曝光核对发梢闪烁、额前高光、低头颈领接触和眨眼峰值，再看越肩轮廓。当前只做 Blender 同光对照，未运行 UE 或 TA 导出。若实机高光抢眼或背面收益不足，保留 v03。

从 ART-26 工作树根目录执行 Blender 后台 -P detail.py 重建、-P validate.py 验证、-P render.py 渲染，再以 Python 和 Pillow 执行 sheet.py 并排输出。脚本路径相对本说明，原帧放在本树 Saved/QY04。复跑请使用副本，避免覆盖释放文件。
