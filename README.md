# Doupo

《斗破苍穹：魔兽山脉试炼》Godot 玩法原型。设计文档见 `docs/GAME_DESIGN_DOC.md`，数值真源在 `game/data/combat_params.json`。

## 当前进度：切片 1+2（圆形 Boss 平台手感测试）

- 圆形 Boss 平台（直径 28m）白模场景 + 越肩 `SpringArm3D` 镜头 + Boss 锁定的简化版（锁定试炼木桩）
- 玄重尺三段普攻（数值、判定扇形、顿帧、震屏、闪白、飘字、连段窗口）
- 爆步闪避（4.5m / 0.28s、0.25s 无敌帧、后摇取消）
- 试炼木桩：掉血、削韧性、2.5s 破韧易伤 +30%、脱战后自动回满

## 操作

| 按键 | 功能 |
|---|---|
| `W A S D` | 移动（相对镜头） |
| 鼠标 | 旋转视角 |
| 左键 | 三段普攻 |
| Shift / Space / 右键 | 爆步闪避 |
| Tab / 中键 | 锁定/取消锁定木桩 |
| F6 / 长按 F7 | 调试：模拟木桩砸击 16 伤害（测受击与闪避无敌帧） |
| F5 | 重置本局 |
| Esc | 释放/捕获鼠标 |

## 运行与自检

用 Godot 4.x 打开 `game/project.godot`，主场景 `res://scenes/main.tscn`。

```powershell
godot --headless --path game -s res://tests/slice1_selftest.gd
```
111
