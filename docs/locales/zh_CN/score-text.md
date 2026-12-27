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
- `\break`、`\pageBreak` 和 `\noBreak`，以及 `\autoBreaksOff`（还有 `\autoLineBreaksOff` 和 `\autoPageBreaksOff`），此后只在文件指定处换行和换页，
- 标记要求的大小、颜色和样式，以及文件不借助 Scheme 自行定义的标记命令，
- `\paper` 设定的纸张、谱表大小、间距、页码和页脚，以及每一行的位置（`line-break-system-details`）：其 `Y-offset` 按 LilyPond 的量法，从页面音乐区域的顶端量到该行墨迹的顶端，不论页面在它上方有什么；`alignment-distances` 设定该行各谱表的间距，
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
- 前言：只含标记的 `\bookpart` 占用自己的页面，`\pageBreak` 开始下一页，`\box \column` 加框，`\justify-line` 铺满其 `line-width`，
- 空白时隐藏的谱表（第一行也可以），写法为
  `\with { \override VerticalAxisGroup.remove-first = ##t }`，
- 行首小节号的外观，在 `\context { \Score … }` 中：`\omit BarNumber`，以及带 `font-size`、`font-series`、`font-shape`、`self-alignment-X` 和 `padding` 的 `\override BarNumber`，
- 不按计数顺延的小节号：`\set Score.currentBarNumber = #20`，
- `\header` 中分成几行的名字：`composer = \markup \right-column { "Franz Schubert" "(1797-1828)" }`，或 `\column`、`\center-column`，
- 页眉和页脚（`oddHeaderMarkup`、`oddFooterMarkup`）：`\column` 中各行的间距由其 `baseline-skip` 决定，`\pad-markup` 设定四周的空白，`\hspace` 用在一行之前，还有 `\if \on-first-page`、`\unless \on-first-page` 或 `\if \on-last-page`，
- 歌词的外观，在 `\context { \Lyrics … }` 中：带 `font-size`、`font-series` 和 `font-shape` 的 `\override LyricText`，以及带 `nonstaff-relatedstaff-spacing.basic-distance`（谱表到第一段歌词）、`nonstaff-unrelatedstaff-spacing.padding`（到歌词下方谱表的空白）和 `nonstaff-nonstaff-spacing.minimum-distance`（各段歌词之间）的 `\override VerticalAxisGroup`，
- 一行力度记号和渐强渐弱记号的位置，从谱表中线算起：`\once \override DynamicLineSpanner.Y-offset = #-6`；以及从音符处移开的力度记号：`-\tweak extra-offset #'(1.5 . 0)\f`，
- 速度记号的大小和位置：`\once \override Score.MetronomeMark.font-size` 和 `extra-offset`，
- 调号与谱号的距离，用于整份乐谱：`\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`。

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

### 静默命令

当 LilyPond 没有写法表达页面所需的内容时，由 Euterpes 自己的命令来说明：这些是空操作函数，LilyPond 执行后忽略，Euterpes 的排版引擎则会遵循（[ADR 12](adr/012-silent-commands.md)）。调用这类命令的文件在一个块中定义它，该块由 Euterpes 写在 `\version` 之后，位于 `% euterpes-commands: begin` 和 `% euterpes-commands: end` 之间。没有这个块，LilyPond 无法运行该文件，因此 `check` 会报告一条警告。

| 命令 | 含义 |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | 写在一行第一个小节开始的地方，与 `line-break-system-details` 相同：该行每个小节末尾的小节线从哪里开始，以谱线间距为单位，从谱线左端（缩进之后）算起，每小节一个数。每小节的音符按其宽度排布，该行在最后一个数处结束。 |
| `\euterpes-places "x1 x2 \| x3 … xn"` | 写在 `\euterpes-bars` 旁边：该行音符的位置，逐小节给出，小节之间用小节线符号隔开。小节中任一谱表上有内容开始的每个时刻对应一个数：符头或休止符的中心，单位同为谱线间距。没有数的小节，或数的个数与其时刻数不符的小节（添加过音符的小节），由 Euterpes 排布。 |
| `\euterpes-space "n"` | 写在顶层，位于乐谱和标记之间：在 Euterpes 的页面上该处多留 `n` 个谱线间距的空白，负数则减少。LilyPond 的页面不变；`\vspace` 会同时移动两者。 |

## 两种排版引擎

你编辑的谱表由 Euterpes 自己的实时排版引擎绘制：速度快，足以阅读和编辑。至于要打印的页面，LilyPond 能把同一段文本排版得更好。参见 [LilyPond 排版](lilypond.md)。

## 安全

Euterpes 的读取器从不运行 Scheme 代码。LilyPond 在排版时会运行，因此除非你已读过乐谱，否则不要排版来源不可信的乐谱。参见[隐私](privacy.md#safety-of-score-files)。
