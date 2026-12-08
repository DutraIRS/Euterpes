# LilyPond 排版

Euterpes 会在你输入时实时自行绘制乐谱。打印页面还可交给专为这种乐谱格式设计的排版工具 [LilyPond](https://lilypond.org)。LilyPond 是**可选项**：Euterpes 绝不会自行下载或安装它，没有它其他功能也能使用。

## 可获得的内容

Euterpes 找到 LilyPond 后，**导出**菜单会增加四项：

- **使用 LilyPond 导出为 PDF**，以及 **PNG** 和 **SVG**。
- **使用 LilyPond 打印预览**：在可滚动窗口中查看页面，可放大、缩小或适应宽度。点击音符附近可让编辑器跳到对应文本位置。（LilyPond 将音符与文本关联；Euterpes 会找到最接近点击位置的链接，因此请尽量靠近符头点击。）

排版需要几秒到一分钟，并在后台运行。文件只会写入你选择的位置。多页图片会写为 `name-1.png`、`name-2.png` 等。

若 LilyPond 拒绝乐谱，会打开窗口显示其消息及所指行。**转到行**会在文本中选中该位置。

未安装 LilyPond 时这些项会隐藏；内置的 PDF、PNG 和 SVG 导出始终可用。

由 LilyPond 排版的文件内部仍保存乐谱副本，与 Euterpes 自己的导出文件一样，因此可重新打开而不丢失内容；参见[每个文件中的乐谱副本](import-export.md#每个文件中的乐谱副本)。

## 告诉 Euterpes 它在哪里

Euterpes 会依次查找“选项”中指定的位置、你的 `PATH`、Windows 常见安装目录（`Program Files\LilyPond*`，以及本地应用数据下的 `Programs\LilyPond*`）和所选文件夹中的 `lilypond.exe`。*选项 ▸ 声音*中的 **LilyPond** 部分会显示是否找到及其位置，可选择文件或文件夹，安装后也可按**再次查找**。若指定位置中没有程序，Euterpes 不会悄悄使用另一个程序。

命令行：`euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`。

## 安全

LilyPond 会将乐谱作为程序运行：文件可以 `\include` 其他文件，也可包含 Scheme 代码（`#( ... )`）。因此 Euterpes 会：

- 在排版包含 `\include` 或 Scheme 的乐谱前要求确认，防止下载的乐谱在你不知情时运行代码。只对自己编写或信任的乐谱选择“是”：代码会拥有与你相同的电脑访问权限；
- 不经过 shell 运行 LilyPond，并设置时限（运行过久会终止）；它在固定清理的临时文件夹中运行，并以该文件夹内的文件传入乐谱。

LilyPond 已没有安全模式：开发者在 2.23.12 版中因无法真正确保安全而移除，后续版本在请求安全模式时会报错。Euterpes 只对仍支持的旧版 LilyPond 请求安全模式（`-dsafe`）。

不会发送任何数据。

## 限制

- 点击定位依赖 LilyPond 写入 SVG 页面的链接。含 `\pointAndClickOff` 的乐谱没有链接，预览只能显示页面。
- 预览是快照：修改文本后需重新打开。
