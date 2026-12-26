# TA-09 · 萧炎 · 少年期 · 青衣 · 锁定移动增量预备

当前仅完成工具自测。基准 `7f22d94`，QY_01、v04 网格、原材质、V03 短闪、二版三拳等 11 包冻结。正式源待制作人发最终哈希，未读取 Travel、未导入正式变体、未更改 Content。

## 隔离流程

1. 按 [QY 复测说明](README.md#本机复测) 建本树空白 `Saved/TA09/QY.uproject`。把上述 11 个包复制到隔离工程相同目录。从工作树根启动 Blender 5.3 后台，使用出厂设置、禁自动执行和 Python 异常退出码。
2. 执行 [travel_export.py](travel_export.py)，在 `--` 之后传一个含三条 Action 的正式 blend 和制作人确认的文件 SHA-256。脚本校验哈希、旧包、QY_01、时长及首尾，沿用 [export.py](export.py) 动作烘焙。若实际分文件或元数据不一致，先对照正式交接再适配。
3. UnrealEditor-Cmd 仅指向隔离工程，启用 PythonScriptPlugin、EditorScriptingUtilities，以 `-run=pythonscript -nullrhi -NoShaderCompile -nosound -unattended` 和 `-script=` 加 [travel_ue.py](travel_ue.py) 绝对路径运行两次。首次仅补三包，再次重载并取前跑与三方向的 37 × 22 个骨变换。每次都比对两处旧包哈希。正式包名限定 A_QY_RunLeft、A_QY_RunRight、A_QY_RunBack，目录沿用青衣 SK。
4. Blender 后台执行 [travel_check.py](travel_check.py)。检查 travel_check.json 的 review 和逐脚数据。UE 局部前 +X、右 +Y，6 m/s 在 60 Hz 每步为 10 cm。以脚踝和趾骨同时接近参考高度的连续采样估计支撑期，检查脚踝反向位移和叠加程序速度后的残差。四组前后与左右组合按同相位局部平移插值和旋转球面插值，侧向权重各 25%、50%、75%。方向反转、支撑缺失、残差超过 1 cm/步或循环接缝超过 0.05 cm、0.1° 标为复查。这是排查提示，仍须按实际客户端相位和混合方式复看鞋底、穿插、姿态与转向。无自动发布步骤。

## 自测记录

用已发布的 ANIM-02 V03 `ccf1f32` 源加 `--probe` 代替正式哈希，限该已发布源的 SHA-256，仅导出旧前跑，在隔离工程使用 TA09_RunProbe 测试包。UE 5.8.4 导入及冷启动重载通过，37 点、0.6 秒、根位移 0，骨点最大误差 0.000554 cm。首尾位置和旋转闭合。左右脚各 6 个支撑间隔，反向检查能检出错误。用原前跑和试导副本做三档同向混合，未触发复查。两处各 11 个旧包哈希一致。未将自测结果用作正式三方向或斜向验收。

create-game-assets 检查来源与轴向、时长和循环。unreal-cpp-gameplay 复用骨架与导入验证，performance-optimization 核查采样和包数，未评估正式变体运行开销。
