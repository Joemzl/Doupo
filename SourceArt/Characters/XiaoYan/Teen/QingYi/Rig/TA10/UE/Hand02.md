# TA-10 · Hand02 闭拳接触查询

萧炎 · 少年期 · 青衣，第一章 1-3。交 CL-12、ANIM-03 做 PM-28 原判定时刻的附加实物筛查。[三角数据](Hand02_closed.json) SHA-256 为 58184bbb6109595eb696713d49ec08ce1617a9a07a8c39dee38d5bb6b8757213。[来源与回读](Hand02_readback.json) 含 UE 参考和事件变换，顺序为 XYZ 厘米、四元数 WXYZ。Hand02 源 2c9e153。UE 取 FitA_v01 共用的 QY_01 骨架及压缩动作，**仅借骨姿，不代表实机已换二版手**。

- hands.hand_l / hand_r 下按 Palm、Thumb、Index、Middle、Ring、Pinky 分组，人物自身左右，去古戒。vertices 为对应手骨局部厘米，triangles 每组三元组从 0 索引，按双面相交，不再转换 Blender 轴。左 2431 点 4774 三角，右 2390 点 4688 三角。Fist=1，Arc 三键均 0，半握、张掌和吸掌不能套用。
- 用结算时钟采样同源动作、混合和代码位移，先用当前手骨组件变换 TransformPosition(v)。掌组的 other_weights 每行 [局部顶点序号, 另一骨名, w, x, y, z]，后三项是该骨局部厘米。对每行加 w × (另一骨变换后的点 − 原手骨变换后的点)。最后统一做一次组件到世界变换。不读上一渲染帧插槽。指组全刚性，无零手权重。左右掌分别有 353、356 个软权重点，忽略前臂后 45 段采样最大误差 1.408、2.009 cm。
- 地面原拳 220 / 200 / 320 ms，三次压缩姿态复原前缘 84.9497 / 84.3535 / 85.2596 cm，对 Blender 最大差 0.0022 cm 以内。先核这三例再测内收试段。沿用原距离、扇形和遮挡，静止也要查终点实际相交，推进只算一次，分别记掌和各指。掌或两指是对照口径。离线角度表不作判定。锁定、自由、空中、移动靶、贴障与伤害结果由客户端实测。
- TA-10 根路径先运行 python Tools/TechArt/TA10/run_batch.py --blender <Blender路径> --ue <UnrealEditor-Cmd路径> --verify-fit，再用 Blender 5.3 后台离线 -P Tools/TechArt/TA10/fit_fist.py。前者在隔离目录重开 52 角色包和 5752e87 的 31 场景包，后者输出 Saved/TA10/HandAudit 下双 JSON。手型、权重、点序或参考骨姿变动后重烘。
