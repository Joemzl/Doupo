# Doupo

《斗破苍穹》Godot 3D 玩法原型（闭环一：MagicLomix / Godot 轻量验证；当前实现第一章「加玛帝国篇」第 2 关「魔兽山脉 · 紫晶翼狮王」垂直切片）。

## 文档导航

- [`docs/WORLDBUILDING.md`](docs/WORLDBUILDING.md)：世界观、章节目录与原著改编对照表
- [`docs/GAME_DESIGN_DOC.md`](docs/GAME_DESIGN_DOC.md)：玩法设计真源（视角、键位、状态机、技能与 Boss 规格）
- [`docs/ACCEPTANCE_LIST.md`](docs/ACCEPTANCE_LIST.md)：闭环一毕业验收清单、调优记录与空间尺度确认表
- [`docs/PROGRESS_LOG.md`](docs/PROGRESS_LOG.md)：追加式开发进度日志
- [`game/data/combat_params.json`](game/data/combat_params.json)：唯一数值真源

## 当前进度：切片 1–4 已完成（待真人完整试玩验收）

- **四段线性白模关卡**：出生点石阶 → 异火祭坛（按 `E` 引动骨灵冷火解锁异火槽并开启山道）→ 过渡山道 → 直径 28m 圆形 Boss 平台（进圈触发登场与空气墙）
- **主角动作与战斗**：
  - 越肩 `SpringArm3D` 镜头 + `Tab` / 中键锁定目标
  - 玄重尺三段普攻（扇形判定、顿帧、震屏、闪白、飘字、连段窗口）
  - `Space` 爆步闪避（无敌帧、极限闪避慢放与回双资源、后摇取消）
  - `Shift` 加速跑、`右键` 正面格挡（爪击/吐息可挡，冲锋/陨石/吼叫不可挡）、`Ctrl` 跳跃（空中可出招）
- **异火与三大斗技**（均含常态与骨灵冷火强化版）：
  - `1` 吸掌 / 寒焰吸掌：8m 内突进贴身拍掌；强化版 3m 小爆发并叠 2 层灼烧
  - `2` 八极崩 / 八极寒心崩：近身重击高削韧；强化版引爆并清空全部灼烧
  - `3` 焰分噬浪尺 / 冷火噬浪尺：穿透尺芒；强化版更宽更远并留下 3s 灼烧带
  - `R` 骨灵冷火：异火满 100 开启，持续 10s，全斗技进化，普攻每段叠灼烧
- **紫晶翼狮王（两阶段 Boss）**：
  - 地面红区预警（扇形/矩形向外扩散；紫火陨落延迟圆圈先满后向中心收缩）
  - 一阶段：紫晶扑击、狮王冲锋（撞墙额外 +0.5s 后摇）、紫火吐息
  - 二阶段（HP ≤ 50% 紫晶狂化）：震地吼叫、攻速 +15%、新增紫火陨落
  - 破韧 2.5s 倒地易伤 +30%；击杀后平台中央掉落异火核心（按 `E` 炼化通关统计，防重入）
- **死亡与重开**：Boss 战死亡按 `F5` 在平台入口前 `z = 15.5` 重生（保留祭坛进度）；其他状态按 `F5` 全量重置

## 操作

| 按键 | 功能 |
|---|---|
| `W / A / S / D` | 移动（相对镜头） |
| `鼠标移动` | 旋转视角 |
| `Tab` / `鼠标中键` | 锁定 / 取消锁定目标 |
| `鼠标左键` | 三段普攻 |
| `Space` | 爆步闪避 |
| `Shift` | 按住加速跑 |
| `鼠标右键` | 按住正面格挡 |
| `Ctrl` | 跳跃（空中可出招） |
| `1` / `2` / `3` | 吸掌 / 八极崩 / 焰分噬浪尺 |
| `R` | 骨灵冷火（异火满 100） |
| `E` | 交互（引动骨灵冷火 / 炼化异火核心） |
| `F5` | Boss 战死亡时入口重生 / 其他情况全量重置 |
| `F8` | 调试：斗气与异火回满，斗技冷却清零 |
| `F6` / 长按 `F7` | 调试：模拟木桩砸击 16 伤害（旧测试场景用） |
| `Esc` | 释放 / 捕获鼠标 |

## 运行与自检

用 Godot 4.x 打开 `game/project.godot`，主场景 `res://scenes/main.tscn`。

```powershell
godot --headless --path game -s res://tests/slice1_selftest.gd   # 移动、普攻、闪避、锁定、镜头（回归）
godot --headless --path game -s res://tests/slice3_selftest.gd   # 斗技、骨灵冷火、灼烧（回归）
godot --headless --path game -s res://tests/slice4_selftest.gd   # Boss 战、关卡、键位、空中出招
```

`game/tests/capture_slice3.tscn` 与 `game/tests/capture_slice4*.tscn` 为状态抓帧测试场景，不在正常启动流程里。
