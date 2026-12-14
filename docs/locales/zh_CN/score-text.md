# 乐谱文本

乐谱是 LilyPond `.ly` 文本文件。Euterpes 把这段文本作为乐谱的唯一副本，并将其读入一个模型，用于绘制、播放和在谱表上编辑。保存时写入的正是你看到的文本。编辑方法请参阅[写谱](writing.md)。

一份最简乐谱：

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

随附的 `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly`（《塞基洛斯墓志铭》，作曲者姓名上方有一幅图画，乐谱下方有一页文字，歌词分别以希腊字母和拉丁字母书写）是一个更大的示例。

## 能理解的内容

Euterpes 能读取 LilyPond 的常用部分，包括曲库中的十首乐曲：

- 相对音高和绝对音高，可使用 LilyPond 的任何一种音名语言（也可用 `\include "english.ly"` 选择），
- 和弦、延音线、圆滑线、连音（也支持 `\scaleDurations`）、倚音，以及多个声部和谱表（`\new Staff`、`\new PianoStaff`、`\parallelMusic`、`\change Staff`），
- 谱号、调号、拍号、速度记号和反复，
- 用 `\include` 引入的、与乐谱放在一起的文件，会显示并播放；其中的音符在各自文件里修改，
- `\break` 和 `\pageBreak`，
- 标记要求的大小、颜色和样式，以及文件不借助 Scheme 自行定义的标记命令，
- `\paper` 设定的纸张、谱表大小、间距、页码和页脚，
- `\score` 之前的顶层 `\markup`，印在其音乐上方，
- 力度记号、奏法记号、延长记号、颤音以及其他常见装饰音和记号，
- 延音踏板（`\sustainOn`、`\sustainOff`）、写在音符处的文字（`^"dolce"`、`-\markup`），
- 文件为记号自定义的简称，按文件中的定义读取：有了 `sn = \sustainOn` 和 `sf = \sustainOff`，`\sf` 就表示松开踏板，而不是突强，
- 作曲者姓名上方的图画：在 `\header` 中写 `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }`，PNG 文件放在乐谱旁边（16 是它以谱线间距为单位的高度），
  图画与姓名彼此居中，位于右边距处；也可以作为 `dedication` 放在标题上方；LilyPond 2.24 及更高版本也会打印它，
- 乐谱下方的文字：乐谱之后的每个顶层 `\markup` 都是一个段落，段落之间留有间距：
  `\justify-string` 两端对齐填满宽度（Euterpes 还会让首行缩进，LilyPond 不会），
  `\wordwrap-string` 左对齐排列，`\fill-line` 居中一行，
  `\center-column { ... }` 将几行放在一起居中，每行可使用各自的 `\italic`
  或 `\bold`；`\with-url` 生成单击即可打开的链接，
- 空白时隐藏的谱表（第一行也可以），写法为
  `\with { \override VerticalAxisGroup.remove-first = ##t }`。

圆滑线、延音线、奏法记号、延长记号、颤音和力度记号都会绘制在谱表上。

Euterpes 不能理解的内容会保留在文本中，绝不删除，并列为问题：在文本中加下划线，鼠标悬停时给出解释，并在底栏中计数。乐谱的其余部分仍会显示和播放。读取器保留但不绘制的内容不算问题。

## Euterpes 自己的附加内容

文件可以携带只有 Euterpes 读取的数据（例如图画的来源），有两种对 LilyPond 安全的方式：

- **自定义 `\header` 字段**，其名称可以带连字符（`euterpes-source = "..."`）；
  LilyPond 会保留未知的标题字段而不报错；以及
- **参数为纯字符串的空操作函数**，在文件顶部的一个块中定义
  （`euterpes-note = #(define-void-function (text) (string?) #t)`），并在顶层、
  音乐内部或音乐周围调用（`\euterpes-note "from page 12 of the scan"`）。该文件无需任何 include
  就能在任何 LilyPond 上编译，Euterpes 会逐字节保留每次调用及其参数。

两者都会被静默读取：它们不算问题，也不会因此丢失任何音符。

## 两种排版引擎

你编辑的谱表由 Euterpes 自己的实时排版引擎绘制：速度快，足以阅读和编辑。至于要打印的页面，LilyPond 能把同一段文本排版得更好。参见 [LilyPond 排版](lilypond.md)。

## 安全

Euterpes 的读取器从不运行 Scheme 代码。LilyPond 在排版时会运行，因此除非你已读过乐谱，否则不要排版来源不可信的乐谱。参见[隐私](privacy.md#safety-of-score-files)。
