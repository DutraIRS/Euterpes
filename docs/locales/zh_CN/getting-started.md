# 入门指南

Euterpes 是一款处于早期阶段的桌面软件。目前它通过 Python 环境运行；尚无稳定的公开安装程序。请经常保存工作，并备份乐谱文件。

首次选择[曲库](library.md)时，默认位置是 *Documents\Euterpes\Library*，其中会放入十首可供试奏的作品。Windows 安装程序若已询问过，则会跳过这一步并立即填充曲库。

## 要求

- Windows 10 或更高版本,64 位;或 64 位 Linux 桌面(已在 Debian 13 上测试;Ubuntu 24.04 及更高版本,以及 glibc 2.39 或更高版本的其他发行版应可运行)。
- Python 3.12 或更高版本。
- 用于播放的音频输出设备。
- LilyPond 2.24 或更高版本为可选项，仅在需要 LilyPond 排版/预览时使用。请谨慎处理来自不可信来源的乐谱文件：LilyPond 文件可能包含可执行的 Scheme 表达式。

在 Linux 上，可在 Debian 或 Ubuntu 中安装 **Euterpes-Linux-amd64.deb**（`sudo apt install ./Euterpes-Linux-amd64.deb`），或将 **Euterpes-Linux-x86_64.tar.gz** 解压到任意位置并运行 `Euterpes/Euterpes`。在支持 Flatpak 的系统中，从发布页面下载 [**Euterpes-Linux-x86_64.flatpak**](https://github.com/DutraIRS/Euterpes/releases/latest/download/Euterpes-Linux-x86_64.flatpak)，用 `flatpak install --user ./Euterpes-Linux-x86_64.flatpak` 安装这个本地文件，再用 `flatpak run io.github.dutrairs.euterpes` 启动。这不是 Flathub 软件包。声音需要 PortAudio（`libportaudio2`），`.deb` 会一并安装；如需印刷品质的刻谱，请运行 `sudo apt install lilypond`。Flatpak 可以读取主目录并使用音频设备。

## 从源代码运行

在检出的仓库目录中创建环境并安装声明的依赖：

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

若要运行测试套件，请使用 `.venv\Scripts\python -m pytest`。开发者使用的 lint、格式化和类型检查命令见[开发环境设置](development.md)。

## 打开并编辑乐谱

使用应用的 Open 命令打开 `.ly` 文件，或从随附的欢迎乐谱开始。文本编辑器是权威来源：乐谱视图由该文本解析而来。请编辑源文本；不受支持的 LilyPond 结构可能无法在实时视图中正确显示。参阅[乐谱文本](score-text.md)。

使用传输栏播放、暂停并在乐谱中移动。使用节拍器控件设置速度或跟拍。音频后端取决于系统可用的音频设备；如果没有声音，请先检查 Windows 中选定的输出设备和应用音量。

## 当前限制

Euterpes 处于测试版 阶段。兼容性仅限于文档所述的解析器子集。OCR/OMR 转换、完整 LilyPond 语言编辑、麦克风音高识别和引导式练习模式都属于路线图工作，并非此版本承诺提供的功能。实时乐谱视图不能替代 LilyPond 的出版级排版。
