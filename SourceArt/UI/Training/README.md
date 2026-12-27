# 后山修炼 · 吸掌与八极崩

[CL-12](../../../docs/engineering/CL-12.md) 原样沿用原型 709ebc1 的图集、导入脚本与 UE 纹理。以下来源及导入设置为原版记录，当前版本另验 HUD。

2026-12-27，PM-15。依据 [GD-06](../../../docs/design/GD-06.md) 的独立教学输入，由制作人使用内置 imagegen 文生图生成一张原创透明图集。左格为青色收拢的掌，右格为金色外放的拳。仅用于玩家已开放的训练斗技，不代表章节正式解锁或异火。

[源图](T_TrainingAbilities.png) 为 1774 × 887 RGBA 原图，无字、无按键。由 [import_ue.py](import_ue.py) 在独立工作树中导入，产物为 [UE 纹理](../../../Content/Doupo/UI/Training/T_TrainingAbilities.uasset)。仅引擎构建时缩至 512 × 256，UI 压缩、sRGB、简单平均 mip、三线性过滤，保留源图透明通道。改版时需登记纹理编辑人，导入脚本会重写同名包。

[运行时 HUD](../../../Source/Doupo/Private/Training/TrainingHUD.cpp) 读取左右各一半的 UV。图标不烧录按键、冷却、消耗和教学状态。1 为吸掌，2 为八极崩。消耗、剩余时间和接招判定读关卡状态，缺图时仍显示文字和按键。

## 复查

用项目 create-game-assets 的 `asset_report.py --require-alpha --json` 核对源文件尺寸比例与非空透明通道，再用棋盘格检查边缘。进 UE 后复核掌拳方向、分格、冷却变暗、回转外弧和接招环。进入自由练习时需保留快捷键，复位应当清除连招提示。加载这两个图标不依赖在线服务。

## 生成提示原文

```text
Use case: stylized-concept. Create one polished 2:1 landscape transparent game HUD sprite atlas, exactly TWO separate circular hand-painted skill medallions side by side. NO writing, no labels, no number or typography. Each half is a square cell, icon centered in its half, left center x 25%, right center x 75%, both y 50%, each fills 89% of the canvas HEIGHT. Identical thin worn antique gold brush circle rims, restrained tiny gold inlays, deep ink navy circular backing inside each medallion. Clean alpha transparency outside the disks, including a gap between them. Left: martial arts energy suction, the single clearly readable pale silver silhouette of an open outstretched hand, palm out, fingers separated gripping the air, jade turquoise vortex calligraphic brush streaks funneling INWARD around the palm. Right: explosive punch, the single clearly readable ivory silhouette of a powerful clenched fist in foreshortened three quarter view striking diagonally toward upper right, exploding OUTWARD through hot amber golden shockwave streaks. Beautiful original Chinese fantasy martial arts skill icons with sweeping gestural ink calligraphy and a few flecks of divine light, exquisite high contrast light/dark shapes, extremely legible at 60 pixels tall. Only the hand/part of wrist and energy are visible, no face or character or body, no rectangle, no typography, no shadows outside rim. Keep art inside each perfect circle, uncropped, no overlaps, balanced pair.
```
