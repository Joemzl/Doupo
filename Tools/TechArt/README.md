# TA-08 · 人形初绑与 UE 导入自检

2026-12-27 · Blender 5.3.0、Windows、UE 5.8.4。通用测试模板，未发布为项目公共骨架。选型见 [TA-07](../../docs/tech-art/TA-07.md)。

## 一次试跑

在仓库根目录执行 PowerShell。默认生成临时人模与双袖、自动蒙皮、进行四次 90° 弯曲检查，导出 FBX 再读回，最后在临时 UE 工程中验证。两个通过标记为 `TA08_UE_PASS` 和 `TA08 PASS`。省略 `--ue $ue` 可只检查 Blender。

```powershell
$blender = 'D:\Softwares\blender\blender.exe'
$ue = 'D:\Softwares\Epic Game\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$flags = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1','-P','Tools/TechArt/skin.py','--')
& $blender @flags --demo --ue $ue
```

## 输入自己的测试副本

将 Rigify **Basic Human** 的 29 根模板骨手动对齐身体。使用米制、正面 −Y、Z 向上、脚底位于原点。对象可见可选、无父级或约束、变换已应用。提供未绑定的单用户身体与服装网格，移除修改器、动画、顶点组和形态键后再做初绑试验。仅在干净副本上准备输入。骨架对象名 `Armature` 预留给导出骨架。

```powershell
& $blender @flags --source .\sample.blend --meta metarig --body Body --cloth Sleeves --ue $ue --output .\sample_check.fbx
```

- `--cloth` 可重复或省略。默认用 Blender 最近面插值，另可用 `--rwt <目录>` 指向可信的、解压后含 `robust_weight_transfer/__init__.py` 的父目录。插件仅加载到当前进程。
- [skin.py](skin.py) 用参考骨生成单根变形骨架，排除辅助骨、限制最多四骨影响、归一化并拒绝漏绑。FBX 回读检查层级、顶点数、高度、绑定关系和权重。导出前刷新姿势矩阵以避免厘米换算后骨点仍在旧位置。
- [check_ue.py](check_ue.py) 由主脚本调用。传统 FBX 导入流程检查骨架、物理资产、单位根骨、+X、身高和五条 IK 重定向链。默认不保留 FBX 或临时 UE 工程。只有指定 `--output` 时才在通过后新建 FBX，已有同名文件会被拒绝。

## 实测与边界

- 临时人模身体 10,922 点、双袖 1,498 点。内置传递与 [RWT v1.2.0](https://github.com/sentfromspacevr/robust-weight-transfer/releases/tag/v1.2.0) 均通过。双侧屈肘时对侧袖位移、双侧屈髋时两袖位移均小于 1 mm。贴身试件未显示必须引入第三方插件的收益。
- UE 读回高 202.988 cm，底部 Z 为 0.014 cm，24 根骨，根缩放 1，五链创建成功。该高度只用于回归。已验证同名输出保护，源文件不回写。
- 隔离试用 [Easy Weight 1.1.3](https://extensions.blender.org/add-ons/easyweight/) 清除了内置传递留下的 14 个空变形组。[GameRig 2.1](https://github.com/Arminando/GameRig/releases/tag/v2.1) 生成 222 根骨，变形骨链只有一个根。两项独立试验均未设为依赖。Chaos Cloth 只确认模块和资产类可加载。AccuRIG 未安装。
- 无正式角色验收。未覆盖手指、表情、松散布料、碰撞质量、真实动画重定向、PIE 或打包。试件未证明复杂腋下和多层衣摆不会串权重。第三方安装包和临时工程均不随工具交付。
