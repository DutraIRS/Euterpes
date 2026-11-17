# 架构

Euterpes 分为五层；测试（`tests/test_architecture.py`）会在导入违反规则时使构建失败。

```text
ui/         Qt 控件。唯一导入 PySide6 控件的软件包。
services/   不依赖 Qt 的用例：打开的文档、播放、练习、导入。
adapters/   硬件和外部程序：声卡、MIDI 端口、LilyPond、OMR 引擎。
dsp/        使用 numpy 进行信号处理：合成器声部、节拍声、音高跟踪。
core/       纯 Python 领域层，仅用标准库：LilyPond 子集、乐谱模型、计时、排版布局、
            练习逻辑和端口。
```

- `core` 只导入标准库。
- `dsp` 导入 numpy 和 `core`。
- `adapters` 导入各自的第三方库、`core` 和 `dsp`；绝不导入 Qt。
- `services` 只导入 `core`。适配器作为构造函数参数传入。
- `ui` 可以导入所有内容。除组合根 `app.py` 外，没有模块导入 `ui`。

每项外部依赖——时钟、声卡、MIDI 端口、合成器、印刷排版器、识别引擎——都由 `core/ports.py` 中的小型 `Protocol` 表示，并在测试中提供伪实现。因此整个程序无需硬件即可测试；移植时只需重写 `adapters/` 和 `ui/`。

这一结构背后的决定见[决策记录](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr)：技术栈（ADR 1）、分层（ADR 2）、文本作为唯一事实来源（ADR 3）、双排版器（ADR 4）和统一时钟（ADR 5）。

## core 模块

| 模块 | 职责 |
|---|---|
| `core/pitch.py` | 拼写音高、音程、调号、MIDI 音符编号 |
| `core/duration.py` | 以全音符精确分数表示记谱时值 |
| `core/model.py` | 乐谱模型：事件、声部、谱表、小节、反复 |
| `core/bars.py` | 将书写时值划分为小节 |
| `core/timing.py` | 速度映射、播放顺序、小节和拍点 |
| `core/playback.py` | 将乐谱转换为带时间信息的发声音符 |
| `core/metronome.py` | 节拍声安排、预备拍、跟拍定速 |
| `core/transport.py` | 播放、暂停、定位、循环、速度比例、保持 |
| `core/midifile.py` | 最简标准 MIDI 文件写入器 |
| `core/lilypond/` | 词法分析器、解析器、解释器、写入器、编辑、文档 |
| `core/engraving/` | 实时排版器的布局 |
| `core/practice/` | 预期音符、跟随器、评估、分段 |
