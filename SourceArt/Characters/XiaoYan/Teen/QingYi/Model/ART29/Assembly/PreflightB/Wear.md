# 萧炎 · 少年期 · 青衣 | 试穿 B 带根可见性

第一章 1-3，PM-28。角色美术交制作人、主美和 TA-10。复核 TA 307af89 的预导出试穿形态及 18° UE 压缩骨姿，未修改 TA、ANIM、正式网格或 UE 文件。**建议保持当前 18° 单轨试穿联调。24 mm 是局部对照，尚未放行。**

[三向同光对照](Wear.png) · [边长与手衣逐姿](sweep.csv) · [拉伸面可见性与姿态键](visibility.json) · [接触可见性](contacts.json) · [f69 局部](Tip.png) · [过渡系数](falloff.csv)

## 核对结果

- 在 7b34449 私有副本上按 307af89 的 fit_wear.py 网格步骤、wear_check.py 驱动回读。对应 50 对零基索引来自 HemStudy02/map.json，带尾 Basis、Spread_L 和 Lift20_L 至 Lift100_L 七键同位，腰封与带尾根皆为 pelvis 1。原锁点与局部 24 mm 版各跑 157 个前跑点、657 个方向混合点和一帧 C3 后闪，共 1,630 例。两组带根最大缝差均 0 mm，左掌五指对十件均无相交。R 表示 120 Hz 前跑索引，D69 表示 24 fps 后闪 f69，取 C3 的 5/24 秒。未用 16° 叠加。D69 必须取 C3/c3poses 的压缩回读，旧压缩表同名动作得出的 10.79 倍不适用于本次。
- 峰值在 i70 即 24 fps 前跑 f14，带尾 192–1897 原长 0.69069 mm，形变后约 10.16 mm。此倍率以试身原始未施加带尾平移的边长为分母。该边本身在抽检四向未命中，但其周围金带有窄折痕、侧后能看到局部挤压。50 对锁住不能保证相邻三角的质量。下表为整条带尾边长比最大值和玩家方向可见三角上的最大边长比。

| 样本 | 307af89 全部 / 可见 | 24 mm 全部 / 可见 | 玩家方向可见的超两倍面数，现版 → 试版 |
| --- | --- | --- | --- |
| R68 | 14.58 / 7.61 | 2.08 / 2.08 | 32 → 10 |
| R70 | 14.71 / 7.67 | 2.09 / 2.09 | 31 → 10 |
| R90 | 7.76 / 4.63 | 1.69 / 未检出超两倍 | 17 → 0 |
| D69 | 10.23 / 5.73 | 1.84 / 未检出超两倍 | 26 → 0 |

- Wear 图每行依次为锁点原版、粉色标出原版有边长超过两倍的三角、24 mm 试验。A 左前，B 左后侧，C 玩家方向。另测 D 正后。正交近景覆盖 174 mm，非游戏焦距。逐面从中心和靠近三顶点的四处取样，对全场射线首击，至少一点首击该面才计可见。可见面峰值按该面三条边统计，未保证拉长的边本身全段外露。未命中不保证任意机位不可见。
- **D69 两版左带尾对左裤均 31 段交线**。约在 (267.6,−150.2,401.9) mm，包围盒约 5.79 × 6.17 × 3.25 mm。TA 交线中心可见采样为左前 17、正后 9、玩家方向 0。Tip 图按原试身同一姿态对照，左列原材质，右列粉色为相交的整张带尾三角，着色区域大于实际交线。该处远离带根，不能通过过渡系数解决。
- 试版让 375 点在 24 mm 表面距离内由锁定逐步恢复自由，含 50 个锁点。对 Basis 与各键逐点执行 `原始点 + w24 × (当前键点 − 原始点)`，其余点保持。实测 R70 的带尾与腰封交线 80 → 7，但对左补边 37 → 53、内衬 36 → 68。D69 对补边 38 → 56。近看尖折减轻，结根偏方，不能仅凭拉伸下降替换。后续应保住锚点、白压线和开口，按曲面方向重整带根支撑环并核对翻边 UV。试版不写回绑定。

## 离线复跑

执行 [wear_sweep.py](../../wear_sweep.py)。输入目录 inputs 仅放 TA-10 307af89 的 Tools/TechArt/TA10/fit_wear.py 和 wear_check.py 两份逐字节副本，Saved/TA10/TrialB/compressed.json、Saved/TA10/BWear/Arm18/c3poses.json、Saved/TA10/TrialB/C3/c3poses.json（改副本名 c3dodge.json）。脚本锁定输入摘要，仅执行私有副本上的组装和测量段。fit 为 7b34449 Study 副本，d 为 Model/ART29，输出路径均须未创建。运行环境为 Blender 5.3，Cycles CPU，影像由 create-game-assets 的 asset_report 与 build_preview_sheet 检查。

```powershell
& $blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 $fit --python "$d/wear_sweep.py" -- $inputs $views
& $blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 $fit --python "$d/wear_sweep.py" -- --contacts $inputs $contacts
& $blender --background --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 $fit --python "$d/wear_sweep.py" -- --tip $inputs $tip
```

仅验离线蒙皮和同方向近景。UE 运行时实际遮挡、材质法线、低 mip、急停、碰撞与性能交客户端、TA 和主美。UV 和预算见 [精修前预检](README.md)。
