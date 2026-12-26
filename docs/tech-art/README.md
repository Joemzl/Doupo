# 技术美术交接

## TA-09 · 后山青衣

萧炎 · 少年期 · 青衣，第一章第 1 关 1-3。由[青衣 v01 确认稿](../art/ART-17.md)进入[可编辑网格](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Model/V04/README.md)、[QY_01 绑定与 UE 导入](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/README.md)和[动作源文件](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Animation/README.md)。以绑定交接页的当前版本为准。新做动作使用骨架副本，保持层级、参考姿势和名称。程序驱动位移以及握拳、眨眼，角色动画原地播放。检查[三拳接触](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/R4.md)后在[主工程](../../Handoff/M1/README.md)复测。

**白衣版已清理。** [TA-05 迁移工程](TA-05.md)和静态预览均已移除。独立动作归档见 [ART-18](../art/ART-18.md)。以下为[旧版](../art/CHARACTERS/XIAOYAN.md)记录，命令和资源名已停用。

**[TA-04 服装修复复测](WUTAN_CLOTH.md)** 记录 ART-08 整合后的抬膝和出拳问题。[TA-01 / TA-02 首轮验证](WUTAN_VALIDATION.md)保留原版与 ART-07 头部、旧绑定的检查结论。

## 首轮工作（历史）

1. 在 [Doupo.uproject](../../Doupo.uproject) 打开 `SM_XiaoYan_Wutan_Preview`，记录正面、斜侧面和背面视口截图。与原预览核对睫毛、长刘海、颈部竖纹、发束高光和布料背面，标出需要改网格、贴图或材质的位置。
2. 用分件低模的工作副本验证骨架与蒙皮。源网格高 174.53 cm，玩法碰撞胶囊高 180 cm，分别核对脚底、角色朝向和胶囊位置。记录抬臂、屈肘、抬腿、八极崩出拳时的变形。
3. 负尺造型就绪后，与客户端对齐持尺、背负挂点和动作位移来源。记录出招、命中、收招关键帧，交主策划按 [战斗设计](../design/COMBAT.md) 回填时序。

材质通道和 FBX 导出约定沿用角色资产说明。交付时写明工作副本、骨架、动画和预览路径，附变形问题与复测结果。和美术对话协商同一角色源文件的编辑时间。
