# TA-10 · QY_01 FitA v01 动作量测副本

萧炎 · 少年期 · 青衣，第一章第一关 1-3。来自 ART-29 c902ffd 锁序三角件，头为 ART-28 fbd4881。**仅供动作接触复测，不作成品或最终碰撞尺寸。** 原参考骨架、22 骨、米制、−Y 前、左 +X、60 Hz 不变。请复制 [QY_01_FitA_TA10_v01.blend](QY_01_FitA_TA10_v01.blend) 后用 Armature 的活动插槽挂接 d0610ba 的 take.json 指定动作，后闪和回架成对使用。不要在本文件上编辑。无动作轨、无自动执行脚本。保持每件点序，眼组件的父矩阵折入网格。驱动均为内部单属性 AVERAGE。

- 直接给 Armature 自定义属性 Fist_L、Fist_R、Blink 写 0–1。Fist 目前使用 ART-29 十指 Flex 的试弯，拇指与指根仍需修。转视按 [眼控表](Head_Edit02.md) 写 Look00 等八键。Blender 脚本批量写完调用 rig.update_tag() 与 bpy.context.view_layer.update()。朝向及算法同头部独立试件。
- 试件 SHA-256 5460c55826e2fed8b8fc3a00e29da56f4bc3389e67e54d80884fb94ff922159d。60 件，155012 点，300426 三角。重开后逐点核对 1–4 个归一化权重，保留指段和美术标记组，这些不参与骨骼变形。绑定自测脚本 Tools/TechArt/TA10/fit_bind.py、fit_test.py。源只读，独立副本放本树 Saved/TA10/FitA/QY_A_Tri.blend。
- [首轮碰撞计数](FitA_checks.json)。左转 45° 单独无头领交，叠低头 20° 检出 32 对，直低头 12 对。满拳左手指间 126 对，静态已有 29 对。指根与掌面为搭接，需分开审。左膝屈髋 78° 左带尾与裤 45 对，前摆与裤 363 对，静态分别 0、38。计数不等同可见穿帮。动作岗先采接触，在拳面、肩袖、鞋底、左带尾和领缘保留问题帧。TA 继续检查可见性与 UE，角色岗接手指形和领缘余量。

## 独立手型二版 · bff74f6

[QY_01_FitA_Hand02.blend](QY_01_FitA_Hand02.blend) · [摘要与替换名](Hand02.json)。2026-12-27 交 ANIM-03 复测 C3。SHA-256 `02fefe363f6b79bb52d444fa2b56146aa2fb1dd459020d2eac8cc304873408bd`，仅按名替换两掌坐标和十指 Basis、Flex→Fist 坐标。48 件其他网格坐标、全部权重、拓扑、UV、驱动与材质槽不变，已重开并测 21 档。沿用首绑脚本的 Armature / Fist_L / Fist_R，不另挂 Flex。保留半握线性插值作为对照，无颈领或下摆修正。已发 UE 试件仍为首绑，切勿混用读数。
