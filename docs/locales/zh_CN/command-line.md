# 命令行

`euterpes-cli` 可以在没有窗口的情况下，完成程序在窗口中所做的事。它与 `Euterpes.exe` 一同安装（也可通过 `pip install` 安装为 `euterpes-cli`），适用于脚本和批处理，例如检查文件夹中的乐谱、转换一批 MusicXML 文件或渲染曲库音频。

```
euterpes-cli check piece.ly                      # 问题；存在问题时退出码为 1
euterpes-cli convert song.musicxml -o song.ly    # MusicXML、MEI、ABC、MIDI、LaTeX、扫描稿或录音
euterpes-cli convert take.mp3 -o take.musicxml   # 通过 LilyPond 从任意格式转换到任意格式
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # 声音（.wav、.flac、.mp3 或 .ogg）；可加 --soundfont your.sf2
euterpes-cli --json check *.ly                   # 以 JSON 响应，供脚本使用
euterpes-cli info piece.ly                       # 标题、拍号、调号、速度、长度及每个谱表
euterpes-cli transpose piece.ly --to Bb -o b.ly  # 转到某调，或使用 --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # 将谱表保存为独立乐谱；不加 --staff 则列出谱表
euterpes-cli library list                        # 曲库及其中的文件夹
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## 命令

- **check** 读取每份乐谱并列出无法理解的内容及行列。加上 `--left-out` 后，还会列出文本保留、但乐谱既不显示也不播放的设置和命令；这些内容仅作提示，不会导致检查失败。读取器保留但不绘制的内容不算问题。未知命令只是警告，除非文件 `\include` 了可能定义该命令的其他文件。在没有定义块的文件中调用 Euterpes 自有的[静默命令](score-text.md#silent-commands)会给出警告：LilyPond 无法运行这样的文件。
- **convert** 导入其他类型文件并将 LilyPond 文本写入 `-o` 或标准输出；若 `-o` 是其他格式（`.musicxml`、`.mid`、`.pdf`、`.mp3` 或任何 `export` 支持的格式），音乐会继续转换到该格式。`--piece N` 可选择包含多段内容的 LaTeX 文件中的某一段、ABC 曲集中的某一首曲调、MEI 文件中的某一首作品，或依次印有多个分谱的 PDF 中的某一个分谱。扫描稿（PDF、PNG、JPG、TIFF、SVG）由 Euterpes 自带的 [homr](https://github.com/liebharc/homr) 读取；录音（WAV、MP3、FLAC、Ogg）会记写为单声部。Euterpes 导出的文件可精确恢复乐谱（参见[每个文件中的乐谱副本](import-export.md#每个文件中的乐谱副本)）。对于扫描稿，会指出需要与页面对照的小节（使用 `--json` 时为 `doubtful_bars`）、未读到音乐的页面（`unread_pages`），以及文字或某种记号的读取失败时该页缺少的内容（`left_out`：页码和缺少的内容），无论 `-o` 指定何种格式；若指定的不是 LilyPond 格式，还会说明该格式无法保存的内容（`loses`）。
- **export** 根据 `-o` 后缀写入图片（`.pdf`、`.png`、`.jpg`、`.svg`）、MIDI、音频（`.wav`、`.flac`、`.mp3`、`.ogg`）、MusicXML（`.musicxml` 或 `.xml`）或文本副本。除非使用 `--no-copy`，文件内部会保留乐谱副本；格式无法保存的内容会写入标准错误（使用 `--json` 时位于 `"loses"` 下）。PDF 依次包含 `\book` 中的每份乐谱，纸张和页边距按文件 `\paper` 的设定；其他格式只取第一份。图片由程序自己的排版引擎绘制；加 `--engraver lilypond` 可改用 [LilyPond](lilypond.md) 生成 `.pdf`、`.png` 或 `.svg`（程序不在 PATH 中时使用 `--lilypond PATH`）。多页图片写为 `name-1`、`name-2` 等。
- **render** 将演奏写为 16 位 WAV；若 `-o` 以 `.flac` 结尾，则写为采样相同、体积约为一半的 FLAC；以 `.mp3` 结尾，则写为 44.1 kHz、192 kbit/s 单声道 MP3；以 `.ogg` 结尾，则写为 Ogg Vorbis。MP3 需要 `lameenc` 编码器，Ogg 需要 `soundfile` 包，二者都随程序附带；缺少其一时会说明并以 1 退出。`--soundfont FILE.sf2` 可使用自带的 [SoundFont](soundfonts.md)（`--preset BANK:PROGRAM` 默认选第一个）；文件不可用时会报错并以 1 退出。
- **info** 显示乐谱内容：标题与作曲者、小节数、拍号、调号、速度记号、秒数、文本中的问题数，以及每个谱表的名称、最低音、最高音；若谱表以乐器命名，还会显示超出该乐器音域的音符数。
- **transpose** 使用 `--to` 将乐谱移调至指定调（`D`、`Bb`、`F#m`、`c minor`），或使用 `--interval` 按音程移调，例如 `"up M3"`、`"down P5"`、`+m2` 或 `--interval=-A4`（P 纯音程、M 大音程、m 小音程、A 增音程、d 减音程）。调号也会移动，其余文本保持原样。
- **part** 列出乐谱谱表；使用 `--staff` 及谱表编号或名称，可把该谱表写成独立乐谱：移除其他谱表，但保留圆滑线、歌词和标题，与“乐器”选项卡的*提取分谱*相同。
- **library** 操作[曲库](library.md)，默认是程序自己的曲库，除非 `--root FOLDER` 指定其他位置。`list` 显示文件夹下所有作品；`add FILE` 添加 `.ly` 或任何 `convert` 能读取的文件，连同 PDF、MIDI 和音频，`--folder` 指定位置（例如 kebab-case 的 `romantic/chopin`），`--title` 和 `--composer` 可覆盖文件内容；`move PIECE-OR-FOLDER INTO` 按 slug 移动作品或文件夹，`/` 表示顶层；`render-audio` 会重新渲染每个作品的音频。

`--version` 输出版本并退出。`--json` 放在命令前。写入文件的命令会返回类似 `{"ok": true, "written": "piece.pdf"}` 的对象；`info`、不带 `--staff` 的 `part` 和 `library list` 返回它们找到的内容，`check` 返回每个文件的问题。失败时返回 `{"ok": false, "error": "..."}`。

## 退出码

| 代码 | 含义 |
|---|---|
| 0 | 全部成功。 |
| 1 | 乐谱有问题、文件缺失或无法创建文件。 |
| 2 | 参数错误。 |

不会向任何地方发送数据；命令行只读取和写入你指定的文件。
