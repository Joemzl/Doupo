# 后山练习场 · 音效

**历史来源**　原型 709ebc1 的 PM-14 及该版 Handoff/M1/Verification.md。 [CL-12](../../../docs/engineering/CL-12.md) 原样沿用两份拟音源、混音与导入脚本和 13 个 UE 包，当前版本另验声音。

用于第一章 1-3 月下独练，PM-14，2026-12-27。两份原始 48 kHz 立体声录音由 OpenAI Sound 根据本项目的环境和武术拟音需求生成。未引用外部音乐、对白或采样。此处记录项目内部试玩用途，商业发行前另核授权与披露。

- `NightCourt.wav` 为 28 秒山风、树叶和远处虫声。`mix.py` 去除低频风噪，首尾等功率交叠一秒，输出 27 秒的双声道循环。
- `TrainingFoley.wav` 为 18 秒分段拟音。按实际波形切出衣袖、木击、拖动、聚气与爆发，分别调整速度、方向、层次和增益。输出 12 个单声道短音。只有实际命中才播放木击或冲击，挥空保留衣袖和蓄力。
- 原始素材和混音脚本保存在此，UE 资产位于 `Content/Doupo/Audio/HillCourt/`。导入后若调整 Cue 名称，需与声音组件同步。不得将云端凭据或续作文件放入仓库。

## 复跑

原型 PM-14 首次接入时 UE 5.8.4 编辑器目标构建和两项 Doupo 自动化测试成功。零音量离屏回放使用 `-game -M1Replay -M1Volume=0 -usefixedtimestep -fps=30 -RenderOffscreen -unattended -LogCmds="LogTemp Verbose"`。加载 13 段声音，环境组件 1 个，三次出拳各播对应木击一次，闪避一次，脚步三次，吸掌、滑动、到位、蓄力、爆发及成功提示各四次。F5 停止上轮短音，环境连续播放。已检查源录音、混音和循环接缝，实际设备响度待试玩。运行时用 `-M1Volume=0.5` 可将后山音量减半，范围 0 至 1，默认 1。

在根目录用安装 NumPy 与 SciPy 的 Python 3.12 执行 `python -I SourceArt/Audio/HillCourt/mix.py`，检查输出峰值、均方根与时长。中间文件写到 `Saved/AudioLab/Waves/`。在启用 PythonScriptPlugin 与 EditorScriptingUtilities 的独立 UE 5.8 工程中，用 `-run=pythonscript -script=<本目录下 import_ue.py 的绝对路径> -unattended -nullrhi` 导入。脚本会替换该工程的同名音效，先核对工程和编辑人。确认 13 份 SoundWave 读回且只有 SW_Moonlit 循环后，按相同相对路径移交后山音效目录。
