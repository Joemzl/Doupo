# 萧炎 · 少年期 · 青衣 | 第四步形体，靴与靴口

第一章 1-3，PM-28。6d74071 指定 B03f 9d72c8c 后装配，来源 ART-29 603bb1d。此批只改双靴和靴口。释放给 TA-10 和主美。右衩另交同序补丁，UV、材质与全套动态未封版。

[四件可编辑副本](Boot04.blend) · [实际减面与合并统计](Boot04.json) · [零基映射](BootMap.npz) · [折边表](../PreflightB/budget.csv)

- TA 在独立 B03f 副本，只调用一次 hem_release()，其后、fit_mesh.assemble 前执行 `report, mapping = runpy.run_path(str(source/'body_boot.py'))['apply'](study['obj'],source)`。source 指本版 Model/ART29 的 Path，study 是 wear_p1.py 的字典。不要同时导入四件。四件原名，先核各点、面映射与 NPZ 逐项相等。改动仅在对象的 mesh datablock，保留现有骨架修改器。合并预期改为 155148 点，300426 三角。此函数不应用 P1 或其他材质。原 6d74071 工具硬校验 156468，TA 需在新版本按计数重新核对，旧版照旧。
- 每件下划线接 old_to_vertex 为原点到目标点，折掉的点映射到保留端。vertex_to_old 是保留点原号。old_to_face 中 -1 为消去的两邻面，face_to_old 为每个现面原号。changed_old 是保留面中顶点引用变化的原面。其余 59 件点序、面序原样。Boot04.blend 的 SHA-256 为 `764a6d94532453fbb7f557ea0110247f79b13e22256cd70f1a6a823177e51d9e`，无骨架和动画，保留顶点组、原 UV 及分裂法线。
- 1320 条内部短边分别减两面，38 mm 以内接地底不动。逐一核非双邻边集合、重复面不增加、改面 UV 无翻转，保留点坐标与权重完全一致。旧删点与影响面心到新面最远 0.230 mm，新改面心到旧面最远 0.091 mm，均为采样值。原纹样形变、UE 法线压缩、踝部转动与滑步待 TA、动作与客户端复验。合并复跑采用 Zone02 callbacks 一次，三材质，未装局部试烘贴图。JSON 里的 destination 仅是 fit_mesh 试验默认返回值，本次未生成 UE 文件。
- 本树运行 `python -B "$d/body_stage.py"`，d 指 Model/ART29。需同级 TA-10 6d74071 脚本和指定缓存、ANIM-03 C2 与 C3 源。只在本树 Saved/ART29/F4 建私有副本。把 body_release.py 的绝对路径传给 Blender，工作目录切至该 F4/TA-10，后台工厂设置、离线、禁自动执行、--python-exit-code 1，脚本后用 -- 传不存在的本树临时输出目录。复跑只在内存更换预期合并点数并精确检查三角与键数。另从空场用 body_read.py 和同一输出目录复读，无需加载角色骨架。
