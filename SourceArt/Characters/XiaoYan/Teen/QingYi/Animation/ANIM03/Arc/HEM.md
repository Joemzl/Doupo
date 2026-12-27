# TrialB 与实际 Hem03 双修 · ANIM-03 交接

> PM-28 已选 TA-10 307af89 的 Swing 18°。真实连续驱动复现 16° 九处手衣相交，CloseArm 只留旧对照。见 [最新复核](STEP.md#试穿驱动索引)。

萧炎 · 少年期 · 青衣，第一章 1-3。供 TA-10、ART-29、CL-12 和制作人试身。旧驱动初测结论：**最小通过档为 16°，按近身自然摆臂优先试 CloseArm，18° Swing 留回退。** 不要叠加两条。若角色与 TA 已选用 Swing，则先保持已测组合，换档须与同版实衣一起核对。

- [CloseArm.blend](CloseArm.blend) SHA-256 03367a3d05ce61f60170ee7bc1787cec602b18faa885e4241d879ac985e90d73。A_QY_RunStartCloseArm → RunStart，A_QY_RunCloseArm → Run。保留原 RunStop。沿 [SWING.md](SWING.md) 的 13 / 37 样本、速度、手型和时钟。仅 upperarm_l。没有写取段表、公共骨架、角色岗和 TA 文件。
- 输入为 7b34449 同一试身、TA 八件连续 update(14) 后对 ART-29 的 Assembly/Hem03/Hem03.blend 增量只施加一次。实物散列 5db1a46a6ede520985e50fddfbc15ee063dfec6331bf29561f40cc89e42d8765。仅前摆、补边、内衬，未额外挪带尾或腰封。腕线按 TA 帧序。 [三排双修对比](Joint.jpg) 从上至下原、16°、18°，对应 f18。16° 左腕 X 250.70 mm，较原外移 92.49 mm，比 18° 收回 11.12 mm。
- [同件试验](combined3.csv) 每档 157 次，间隔 1/120 s。沿原与 18° 的左臂局部最短弧比较。原手衣 31 次，f18 有 1302 对。15° 仍在 i120=78–82、90 有交。16 / 17 / 18° 手、袖口、前臂均无交。另用 [独立 16° 烘焙回读](closearm.csv) 复跑 157 次，三项仍零。未保证 15–16° 之间、UE 压缩误差、任意相位急停和斜混。若缩幅后拇指擦白边，回退 18°，不再压薄衣片。
- 左右裤列统计前摆、补边、带尾与裤的交对，不含常态内衬搭接。16° 左裤峰 135 对，18° 峰 116，对右裤均有 66 个采样点重叠，峰 313。隐层交叠需主美看外露，不能据手部归零判衣装通过。[原衣 18°](combined0.csv) 对照可见此类交叠已存在。开臂影响 TA 的腕回折，不能独立缩放后直接替换。
- 复跑沿 SWING 环境。复制角色岗 hem_b03.py、Assembly/Hem03 下同名 blend 与 index.json 到自己 Saved/Anim03/TrialB/Hem03。依次执行 hemcheck.py、minimal.py、mincheck.py、jointfilm.py。hemcheck.run(0) 可复算原衣 18°。保留拼图 f90 三张原图于本树临时目录。没有用中间裁片试验充当发布衣装。

## 6b5f3c4 发布版再核

角色稿提交后用同一库与正式 hem_b03.py（9e83c4bb40b566597478b6ddc603e8e914b750c0423513200de746256ed0c5b4，新增高抬腿 86–96° 的内褶旋转）重跑全部五档和独立 16° 源。combined3.csv、closearm.csv 与初测逐行一致。15° 在 0.75 s 仍有左拇指与带尾 8 对。16° 为本轮最小通过版本。Joint.jpg 所在时点髋屈曲约 48.7°，不受新增高抬腿分支影响。TA 缓存快照继续使用 d35e4f57 开头的 fit_b_movie.py。
