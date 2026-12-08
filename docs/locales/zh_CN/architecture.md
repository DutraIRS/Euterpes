# 架构

Euterpes 分为五层；测试（`tests/test_architecture.py`）会在导入违反规则时使构建失败。

```text
ui/         Qt 控件。唯一导入 PySide6 控件的软件包。
services/   不依赖 Qt 的用例：打开的文档、播放、练习、录制、导入。
adapters/   硬件和外部程序：声卡、MIDI 端口、LilyPond、homr、MP3、Ogg。
dsp/        使用 numpy 进行信号处理：合成器音色、音色库、节拍声、音高跟踪。
core/       纯 Python 领域层，仅用标准库：LilyPond 子集、乐谱模型、计时、排版布局、
            练习逻辑和端口。
```

- `core` 只导入标准库。
- `dsp` 导入 numpy 和 `core`。
- `adapters` 导入各自的第三方库、`core` 和 `dsp`；绝不导入 Qt。
- `services` 只导入 `core`。适配器作为构造函数参数传入。
- `ui` 可以导入所有内容。除组合根 `app.py`、`__main__.py`，以及 `cli.py` 和 `cli_tools.py`（它们借助排版器的绘制器在屏幕外绘制图片）外，没有模块导入 `ui`。
- Android 应用的外观层 `mobile.py` 及其组成部分 `mobile_*.py` 导入 `core`、`dsp`、`services`、`paths` 和 `i18n`，用于相机扫描的 `omr_worker`（连同 homr），以及用于 LaTeX 块的 latex2mathml；从不导入 Qt 或 `ui`。

每项外部依赖（时钟、声卡、MIDI 端口、合成器、印刷排版器、识别引擎、MP3 编码器）都是 `core/ports.py` 中的一个小型 `Protocol`，并在测试中提供伪实现。正因如此，整个程序无需硬件即可测试。

代码遵循三条规则：

1. **文本即真相。** 乐谱是一个 `.ly` 文件。在谱表上所做的编辑是返回文本编辑的纯函数（`core/lilypond/note_edits.py`、`editing.py`）；乐谱模型从不被修改后再写回。
2. **精确时间。** 书写位置和时值是全音符的 `Fraction`（分数）。只有到边界处才转换为浮点秒数。
3. **端口，而非硬件。** 端口与它的第一个使用者一起添加。

这一结构背后的决定见[决策记录](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr)：技术栈（ADR 1）、分层（ADR 2）、文本作为唯一事实来源（ADR 3）、两种排版引擎（ADR 4）、统一时钟（ADR 5）、保持为 LilyPond 的乐谱格式（ADR 6）、基于 Chaquopy 的 Android（ADR 7）、先渲染再播放（ADR 8）、阅读与编辑（ADR 9）、向乐谱文本添加内容（ADR 10）以及适用于所有平台的同一核心（ADR 11）。

## core 模块

| 模块 | 职责 |
|---|---|
| `core/pitch.py`、`duration.py` | 拼写音高、调、音程；以精确分数表示的时值 |
| `core/model.py` | 乐谱模型：事件、声部、谱表、小节、反复 |
| `core/lilypond/` | 词法分析器、解析器、解释器、写入器、文本编辑、文档 |
| `core/editing/` | 以纯数据表示的谱表工具，由桌面版和 Android 共用：启用的工具、选择、放置、小节操作 |
| `core/bars.py`、`timing.py` | 将时间划分为小节；速度映射、播放顺序 |
| `core/playback.py` | 将乐谱转换为带时间信息的发声音符 |
| `core/metronome.py`、`transport.py`、`looping.py` | 节拍声和预备拍；播放、定位、速度；循环和速度渐变 |
| `core/engraving/`、`engraved.py` | 实时排版引擎的布局；LilyPond 的排版结果 |
| `core/practice/` | 预期音符、跟随器、评判、校准、薄弱点统计、建议 |
| `core/exercises/` | 练习的音乐（乐句规划、节奏、旋律）及听写的批改 |
| `core/recording.py`、`transcription.py` | 实时演奏的音符，转换为乐谱；把录音中听到的单一声部记写下来 |
| `core/importers/`、`core/exporters/` | 导入 MusicXML、MEI、ABC、MIDI 和 LaTeX，并做扫描页所需的修复；导出 MusicXML |
| `core/carrier.py` | 每个导出文件中所含的乐谱副本 |
| `core/latex_page.py` | 为没有 TeX 的手机把 LaTeX 块做成带 MathML 的网页 |
| `core/instruments.py`、`tuning.py` | 乐器音域；调音器的数学计算和琴弦 |
| `core/library.py` | 曲库中乐曲的元数据 |
| `core/midifile.py` | 最简标准 MIDI 文件写入器 |

## 其他各层

| 层 | 示例 |
|---|---|
| `dsp/` | `synth.py`（内置音色）、`sf2.py` 和 `soundfont.py`（SoundFont 2 文件）、`switching.py`、`offline.py`（渲染为采样）、`flac.py`（FLAC 导出，仅用 numpy）、`pitch.py`（YIN）、`click.py`、`woodblock.py`（节奏游戏的声音） |
| `adapters/` | `audio.py`（声卡）、`midi.py`、`lilypond.py`、`omr.py`（homr，由 `omr_worker.py` 在独立进程中运行；与该进程一同位于 `euterpes/` 中的 `omr_words.py`、`omr_wedges.py` 和 `omr_pedal.py` 读取页面上的文字、渐强渐弱记号和踏板）、`mp3.py`（LAME）、`ogg.py`（Ogg Vorbis，通过 soundfile）、`sound_files.py`（录音，通过 miniaudio）、`updates.py`、`downloads.py`（音色库和 Tectonic，以 SHA-256 校验） |
| `services/` | `session.py`、`player.py`、`render_playback.py`、`practice.py`、`progress.py`、`recorder.py`、`library.py`、`importing.py`、`listening.py` |
| `ui/` | `main_window.py`（连接各部分；`window_parts.py` 构建其组成部分，`*_controller.py` 文件承载其各项功能）、各页面、`exercises.py`（练习选项卡）、`staff_editor.py`（把谱表手势转换为文本编辑）、`score_view.py`、`theme.py`、`tutorial.py` |

可变状态只存在于少数几个服务中；`core` 中的模型是冻结的（`slots` 数据类）。
