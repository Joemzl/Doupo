# 萧炎 · 少年期 · 青衣 | 同姿复拍更正

PM-28 第一章 1-3。**复核请只取 Sync 目录。** 原图和原始日志均在原处保留。以下均为 TA-10 的 Saved/TA10/BWear/Wear/ 子目录，见[复核表](Sync04.json)。临时条件试拍不代替客户端入口。

- 已复现 BenchMipFull/Auto_Closed0_lit.png 的 CPU Blink=1、渲染像素仍睁开。Moon08Reference 和 Moon08Baked 的 Half0_lit 同样不可靠。原脚本在姿态、相机、通道改变后提交两次捕获，只验 CPU 口径和 PNG 完整性，未独立验眼裂像素。现有证据定位到采样与像素不一致，未确认具体哪一级缓存。旧图不再作为表情与颏下依据。
- wear_face.py 先标相机切换并丢弃一次预热画面，在同一时刻重新应用姿态，核对两次形态表、组件 Blink、目标权重，再完成捕获和逐张散列。切姿测试为睁、半、闭、复开、抬头、低头和右闪，分开颜色与法线。wear_sync_check.py 独立解码眼窗，逐张核日志及摘要。BenchMipFullSync 的自动及 0/2/3/4 级、Moon08ReferenceSync 和 Moon08BakedSync 共 42 组角度和通道组合，半闭变化量均介于睁眼和全闭之间，复开回到原位。眼窗用 RGB 任一通道差值大于 15 的像素计，不代表解剖眼裂面积。
- UE08 请主美看 Moon08BakedSync 的 Half0_lit、Closed0_lit、Reopen0_lit 和 Down2_lit。低头时灰带仍在。同一颏底窗口 x412–465、y514–549，8 位 RGB 平均绝对差，Bake02 对 B03f 为 11.23，暂接 AO=1 后对 Bake02 为 0，改切线法线为平坦后为 0.57，两者一起改也为 0.57。恢复材质后与原拍一致。优先查网格分裂法线、颏下曲面与受影。保留已改善的耳下，不在底色里涂补阴影。不要用未复拍的旧对照替代以上结论。

仅在 UE08 临时场景副本运行 TA10_BENCH=Night，原技术光运行 MipFull，均 TA10_SKIN=FaceP1，进入复核前清空 TA10_BODY04。保留原反例，不覆盖原试片。
