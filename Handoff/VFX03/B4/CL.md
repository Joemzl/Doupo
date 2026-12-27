# PM-28 · 八极崩命中出力 · CL-12 试接

VFX-03 独立对照，供主美与制作人选择。基线 CL 584de9e，Wear3 aaf6e32 dirty=1 的青衣试穿 B / 307af89 / UE08。仅限 CH01-LV01-S03 后山。保留现版，候选默认关。现有八个槽位、计时、六个 Niagara 系统、命中逻辑、爆点、地波均不动。

- 唯一新依赖为候选材质 `/Game/Doupo/FX/VFX03/M_BurstPalm`，用现有地波同款 `/Engine/BasicShapes/Plane`，单独隐藏的可移动 StaticMeshComponent、无碰撞无阴影，正常深度，独立 MID。缺失时退回现版，不影响进入。无需新事件、Niagara 参数或插件。
- 在 RefreshBoneTransforms 后的 RouteFX、现有 StopSlots 之后，只在 `Change.Start & V::Bit(V::Impact)` 且确有 Burst 的 Hit 时调用一次。冻结当帧 `hand_r` 世界点 H 与已有 `Contact+Normal*5` 爆点 E，禁止从 Chain、Start、Miss、命中计数或摁键补播。无手骨或投影无效跳过。仍由原路由处理去重、遮断、重置。
- 取当前出图机位，X=normalize(E-H)，Z 为朝眼方向，用 MakeFromXZ。以 1280 宽为基准求 H 和 E 的投影像素差距 P。跟拍近投影压短压暗，退化时省略。保持世界位置不追手，禁止穿透。用客户端现有 Loop.Real 的首次显示样本驱动 Phase，0 起、0.090 秒隐藏，不变更 Loop.Clock、顿帧或任何现有槽的期限。
- StopSlots 含 Impact、ClearFX、复位、中断、EndPlay、关闭试验时同步隐藏并丢弃起点与计时。沿用 H 保留。空崩仅保留原有空招，出力、冲击、地波都不出现。选用前在双档新构建中对照跟拍、侧拍、近距、远端、空崩、活跃期间 F5、打断、重复和旧轮次。

接入参考与实测见同目录说明和 [生成源](../../../Tools/VFX/VFX03/B4/)。仅从获选提交取新材质，勿整目录覆盖。

## 已放行独立试接包

单文件提交 `563121460d554e37e60ba8108262937351923856`，仅取 [M_BurstPalm.uasset](../../../Content/Doupo/FX/VFX03/M_BurstPalm.uasset)。SHA-256 为 `e7b75a9c32098cf00f5c955abe362e75773a876dec76422f2586d89a0f55e2be`，7986 B，UE 5.8.4。材质只有两个标量 Phase 与 Gain，无新纹理或系统。先将新组件预创建并预热，沿用现有可见域内预热结束隐藏的策略。关闭时完全不加载或禁用新组件，不依赖它进入场景。

### 参数与变换

[无 UE 依赖的参考状态](../../../Tools/VFX/VFX03/B4/BurstPalm.h) 与现有 TrainingFX.h 同路由。CL 可直接按下面算法接入，无需增加路由槽位。

1. 只有消费 `Change.Start & V::Bit(V::Impact)` 的那一次取点。取当前帧刷新后的 H=hand_r、E=Contact+Normal*5（与 NS_Impact 完全相同），D=|E−H|。只取视口内有效投影，P=两点像素间距×1280/有效视口宽，使用渲染视角，保持与 M1Projection 同 FOV。若出图相机晚于 RouteFX 更新，可先存本帧 H/E，出图前同帧消费。侧拍同理。D≤24 cm、P≤12 px、出拳方向背离 E 或投影失败时仅跳过气痕。
2. W=clamp((P−12)/44,0,1)，Span=min(D−14,52)×(0.70+0.30W)，Gain=0.24+0.76W。以上只算一次并冻结。Plane 100×100 cm，局部 +X 从拳指向爆点。下列为变换片段。

```cpp
const FVector X = (E-H).GetSafeNormal();
const FVector Center = H + X*(9. + Span*.5);
const FQuat Q = FRotationMatrix::MakeFromXZ(X, Eye-Center).ToQuat();
Stroke->SetWorldTransform(FTransform(Q, Center, FVector(Span*.01,.24,1.)));
StrokeMID->SetScalarParameterValue(TEXT("Gain"), Gain);
StrokeMID->SetScalarParameterValue(TEXT("Phase"), 0.f);
Stroke->SetVisibility(true);
```

3. 首次显示记 Born=Loop.Real。此后只写 Phase=(Loop.Real−Born)/.090，首个达到 .090 的采样先隐藏。禁用、时间倒退、清理时令 Born 无效并隐藏，不再写 Phase。独立表现不改原计时；不能沿用 WaveStart 的战斗时间，否则顿帧会延长气痕。F5 新轮拒绝旧帧待发项。若同帧先收到有效 Hit 再清理，清空待发的 H/E。
4. 跟拍 f869 实算 P≈25.50，Gain≈.473，Span≈37.0 cm。侧拍 P≈77.14，Gain=1，Span≈46.8 cm。远端最多 52 cm，不补齐剩余空隙。近处只减这一层，绝不移动或重播命中与地波。

### CL 补验

双档实机保留人物、桩和按帧数据，A 关闭 / B 开启交主美和制作人对照。B4 参考 Wear3 f840–899，两招同轮，f869 同帧见爆点、地波和拳端短痕，30 Hz 新层 f869–871，f872 前后不见；60 Hz 最多 6 个连续采样。记录 round/id、D、P、Gain、Born、Phase、visible 和停止原因。打断或 F5 在第一、第二个活跃采样插入；空崩含背向、超距，两种均无三层。远端选判定已有的合法命中样本；近端投影退化、空中出招、H、重复回调、重置和旧轮次都要核。侧拍不要加 -M1NoFX。正式判定与摄像归 CL，不为气痕改镜头。
