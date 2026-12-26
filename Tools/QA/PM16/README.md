# 后山实机录像复跑

PM-16，UE 5.8.4。这个工具录制原关卡连续渲染的帧序列，把游戏中实际触发的音效逐帧对齐。所有输入通过同一套移动和出招逻辑，环视用鼠标方向增量，录制过程中不改位置、冷却、教学状态和伤害。正常从编辑器运行的玩家不会启动展示。

## 本地操作

先在主工程按 [Training.ps1](../../M1/Training.ps1) 编译编辑器目标并通过自动化。需要 Git LFS 实体、引擎、Python 3.10 以上、NumPy、SciPy、ffmpeg 和 ffprobe。输出目录只供一条录制进程使用，运行前结束同一工作树的其他 Movie 录制。下次录制会重用 `Saved/M1/Frames` 下的同名画面。需要保留原帧时先另存。

```powershell
./Tools/M1/Training.ps1 -Build -Mode Tests
python -I Tools/QA/PM16/capture.py --fps 30 --width 1920 --height 1080
python -I Tools/QA/PM16/capture.py --standard --fps 60 --width 1280 --height 720
python -I Tools/QA/PM16/capture.py --practice --fps 60 --width 1280 --height 720
```

- 第一种录 22 秒。出生后环视一周，走近并锁定，打完三拳，后闪，吸掌接八极崩。H 转自由练习、F5 重来，再直接用两招。结果须完成教学和一次自由连招。
- `--standard` 录 15.2 秒。完整教学一次，连续三次复练。与 [GD-07](../../../docs/qa/GD-07/README.md) 对照。
- `--practice` 录 22 秒。先锁定横移，故意断拳，重新连出三拳。后闪再吸掌，第一次不按 2，等接招超时，退开后重试。首轮累计 7 击 240，完成后才切换并复位，自由练习 2 击 85。见 [PM-18 自动化](../../../Source/Doupo/Private/Training/TrainingPracticeTests.cpp)。
- 三条路线都能用 `--fps 30` 或 `--fps 60`。引擎目录不同时追加 `--engine` 和本机 Engine 目录。输出为 `Saved/M1/Tour-30/`、`Saved/M1/Standard-60/` 或 `Saved/M1/Practice-60/` 等目录。每次输出 Training.mp4、Recording.json、Training.wav、Run.log 和 Console.txt。日志含本机路径，提交前只提取验收所需字段。

## 核验方式

[按键时间表](../../../Source/Doupo/Private/Training/TrainingReplay.h) 和 [音效组件](../../../Source/Doupo/Private/Training/TrainingAudio.cpp) 是录制依据。UE 固定步长、离屏、`-M1Volume=0`，不向扬声器放声。保留环境调入和引擎预热，首帧起持续抓取，检查每张 PNG 的更新时间、分辨率与序号，按固定帧率顺序编码，无补帧或拼接。

声音由项目 [原始音效](../../../SourceArt/Audio/HillCourt/README.md) 重建。对齐每次实际触发的帧号、增益与音高，用同场次的出招、牵引、命中和连招记录逐项核对。F5 终止上一轮短音，山风持续。为视频保留峰值余量并在尾部淡出，未录制操作系统混音、设备延迟或引擎最终总线效果。输出为 H.264 加双声道 48 kHz AAC。读取编码结果校验帧数、音轨时长和声道。截图写盘会拉长墙钟时间，录制速度不能代替独立帧耗测试。

录像须加载八段基础动作、三段方向跑动、四套特效、牵引和地波。记录当前 Git 提交、输入改动数、录像和日志哈希、事件与音效时间表。交付前核对本轮编译、复验与录制的提交一致，输入改动数为 0。
