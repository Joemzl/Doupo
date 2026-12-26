# TA-09 · 萧炎 · 少年期 · 青衣 · 锁定移动交接

**制作人可单取 `5d9eb8f`**。仅向 `/Game/Doupo/Characters/XiaoYan/Teen/QingYi/` 新增以下三包。基准 `44854f9` 的 QY_01、v04 网格、材质与八段原动作逐包 SHA-256 一致。新包与 Rig 已释放，客户端接选向、程序位移与混合，主美复核绕桩及换向。未改主树或任务表。回退时先解除新增引用，再退回上述基准。

[UE 实拍](UE_Travel.png) 从上到下为左、右、后，从左到右为 0、0.15、0.30、0.45 s。左、右为正面机位，后退为侧面。 [实测与包哈希](Travel.json) · [ANIM-02 源与补偿说明](../Animation/Travel/README.md)

| UE 包 | Blender → UE 局部 | UE 原始与压缩骨点最大差 cm | 最大转角差 ° | 支撑期水平残差峰值 cm |
| --- | --- | ---: | ---: | ---: |
| A_QY_RunLeft | +X → −Y | 0.009465 | 0.12024 | 0.05712 |
| A_QY_RunRight | −X → +Y | 0.009623 | 0.11250 | 0.05917 |
| A_QY_RunBack | +Y → −X | 0.009855 | 0.15244 | 0.06030 |

## 接入和风险

- UE 角色前为 +X、右为 +Y。以速度在角色空间的投影选方向。三段均为原地循环，根运动关闭。沿用前跑相位和握拳程序，切换方向保持相位，播放倍率建议用实际水平速率除以 600 cm/s。0.6 s 一圈，60 Hz 共 36 个间隔、37 点，F1–7 右脚支撑，F19–25 左脚支撑。按 6 m/s 每个支撑段内角色前进 60 cm，支撑踝相对身体向反方向运动约 60 cm。
- **持续斜跑不宜直接混合。** 用 UE 压缩骨姿在本地按骨骼局部平移线性插值、旋转球面插值，四象限各采七档恒定侧向权重。120 Hz 下最大支撑踝水平残差 19.37 cm，出现在后右 45°。以 [pelvis.json](../Animation/Travel/pelvis.json) 做离线补偿估算后，28 组最大 0.86 cm，四种 45° 最大 0.091 cm。骨盆修正峰值 11.79 cm，须核对急停和换向跳动。此表未写入动作包，客户端未接入。建议先验证三个主方向，未接补偿前限用短过渡。
- 数值覆盖踝骨位置。鞋底实际沉降、绕桩、斜向混合过渡、贴墙、攻击切换与运行开销仍需主工程验收。动作岗的鞋底和分件检验范围见源说明。未替客户端或主美作实机结论。

## 验证和复跑

1. 源 `028d8ec`，文件 SHA-256 为 `7389695f59ed79c9fc357307a2bbf99ff2d22467730f3bfbaefd285325518b60`，与 LFS 记录一致。Blender 5.3 逐骨核对名称、父子与参考矩阵，22/22 一致。3 × 37 点 Armature、root 恒等。UE 参考骨原点与轴变换后 QY_01 最大偏差 0.000068 cm。
2. 按 [本机复测](README.md#本机复测) 在 Saved/TA09 空白隔离工程预置旧十一包。在本树根 Blender 后台运行 [travel_export.py](travel_export.py)，在 `--` 后传 Travel 源 blend 及上述哈希。以 UE 5.8.4 Python 命令行运行 [travel_ue.py](travel_ue.py) 两次，仅首次导入，第二次冷重载读取 RAW、COMPRESSED 以及参考姿态。37 点导出与 UE 原始骨点偏差小于 0.001 cm，73 点原始与压缩差见表，压缩首尾位置和旋转闭合。
3. UE 静音离屏执行 [capture.py](capture.py) 和 [playback.py](playback.py)，实测 SkeletalMeshComponent 111 时刻 × 22 骨相对导出偏差小于 0.01 cm，三条 PIE 连续播放均到 0.6 s，根位移 0。Blender 后台运行 [travel_check.py](travel_check.py) 看 F1–7、F19–25 的逐步残差，再执行 [travel_support.py](travel_support.py)，在 `--` 后传 pelvis.json，生成 support.json。斜跑计算采用 w = |Y| / (|X| + |Y|)，每八分之一采样，方向归一化。表系数按相位循环插值，补偿仅施加在骨盆及子树。
4. create-game-assets 核对 12 张 640×800 实拍和轴向，unreal-cpp-gameplay 核对骨架、组件和 PIE，performance-optimization 检查采样、依赖与压缩偏差。已清理隔离测试资产。
