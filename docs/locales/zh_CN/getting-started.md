# 入门指南

## 系统要求

- Windows 10 或更高版本（64 位），或 64 位 Linux 桌面：已在 Debian 13 上测试；Ubuntu 24.04 或更新版本，以及 glibc 2.39 或更新版本的其他发行版应可运行。
- 一个声音输出设备。
- 可选：MIDI 键盘或麦克风，用于[练习](practice.md)和[录制](recording.md)。
- 可选：[LilyPond](https://lilypond.org/) 2.24 或更高版本，用于印刷品质的排版。

## 安装

1. 从[最新发布版](https://github.com/DutraIRS/Euterpes/releases/latest)下载 **Euterpes-Setup.exe** 并运行。或者解压 **Euterpes-Portable.zip** 并运行 `Euterpes.exe`。
2. 安装程序会询问要下载哪个音色库（也可以不下载），以及把你的乐曲**曲库**放在哪里（除非你选择其他文件夹，否则为 *Documents\Euterpes\Library*）；参见[曲库](library.md#choose-where-it-lives)。静默安装可使用 `/LIBRARY=<folder>` 和 `/SOUNDFONT=light|standard|best|none`。
3. 安装程序还可以创建桌面图标，并将 `.ly` 文件与 Euterpes 关联，双击即可打开。Euterpes 只保留一个窗口：运行期间打开的文件会进入该窗口，窗口会先询问是否保存你的更改，然后切换到最前面。

所有软件包都在[最新发布版](https://github.com/DutraIRS/Euterpes/releases/latest)中，各自的 SHA-256 校验和列在 `SHA256SUMS.txt` 里：

| 软件包 | 适用于 | 方法 |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 和 11，64 位 | 运行它。它会像上面那样询问音色库和曲库。 |
| **Euterpes-Portable.zip** | Windows，无需安装 | 解压到任意位置并运行 `Euterpes.exe`。设置和日志与安装版一样保存在 `%LOCALAPPDATA%\Euterpes`，首次运行时会询问曲库放在哪里。 |
| **Microsoft Store** | Windows | 从 Store 获取；Store 会自动保持更新。 |
| **Euterpes-Linux-amd64.deb** | Debian 和 Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | 任何 64 位 Linux | 解压到任意位置并运行 `Euterpes/Euterpes`。 |
| **Euterpes-Linux-x86_64.flatpak** | 任何支持 Flatpak 的 Linux | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`，然后 `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | 任何安装了 snapd 的 Linux | 运行 `sudo snap install euterpes`，或从 [Snap Store](https://snapcraft.io/euterpes) 安装；它会自动保持更新。 |

声音需要 PortAudio（`libportaudio2`），`.deb` 会一并安装；如需印刷品质的排版，请运行 `sudo apt install lilypond`。Flatpak 可以读取你的主目录并使用声音设备；snap 则通过其接口插槽请求同样的权限。

Euterpes 无需账号，也无需联网。

## 首次启动

**你应当看到**“写谱”页面，并已打开《塞基洛斯墓志铭》：左侧是 LilyPond 文本，右侧是谱表，底部是播放栏。

有两项内容可能会出现一次：

- **选择你的曲库。** 为你的[曲库](library.md)选择一个文件夹。默认是 *Documents\Euterpes\Library*。其中会放入十首可供试奏的乐曲。如果是通过已询问过此项的 Windows 安装程序安装，则跳过此步，并立即填充曲库。
- **俄耳甫斯之旅。** 一场简短的冒险，一次教一项技能，带你熟悉程序。选择*开始冒险*或*暂不*。它会一直在**帮助**菜单中等你。

## 窗口

左侧导航栏用于选择页面：

| 页面 | 快捷键 | 用途 |
|---|---|---|
| 写谱 | Ctrl+1 | 文本和谱表。 |
| 练习 | Ctrl+2 | 演奏你的声部。 |
| 调音器 | Ctrl+3 | 为乐器调音。 |
| 节拍器 | Ctrl+4 | 带摆动钟摆的节拍声。 |
| 曲库 | Ctrl+5 | 你的乐曲。 |

导航栏下方是**捐赠**（Euterpes 是免费的；“捐赠”会打开 Ko-fi）和**选项**（Ctrl+,）。

底栏包含“播放”“停止”、速度、节拍器按钮、麦克风和声音开关，以及文本中问题的计数。

## 打开乐谱

按 **Ctrl+O** 并选择一个 `.ly` 文件。也可以带着文件启动 Euterpes：`Euterpes.exe piece.ly`，或者从资源管理器或文件管理器把文件拖到窗口上：`.ly` 文件会被打开，其他文件（MusicXML、MIDI、录音、扫描页）则会被导入。要导入其他类型的文件，请参见[导入与导出](import-export.md)。

按 **Ctrl+S** 保存。Euterpes 保存的正是你看到的文本。如果在 Euterpes 读取之后有其他程序修改了该文件，会先询问你，并把那个版本以另一个名称保留在它旁边。

## 主题和语言

*视图 ▸ 程序主题*（或“选项”）提供跟随 Windows（在 Linux 上为跟随系统）、浅色、深色、棕褐色、午夜色、黑色和高对比度。所做选择会被记住。*选项 ▸ 常规 ▸ 语言*用于选择语言（下次启动时生效），*选项 ▸ 辅助功能*可把整个程序的大小设为 100% 至 200%。“选项”中还有*在窗口边缘将编辑器中的长行换行显示*：默认关闭，因此较长的小节会保持在文本的同一行；勾选后，文本会按面板宽度换行。

## 更新

启动约四秒后，Euterpes 会向 `https://dutrairs.github.io/Euterpes/version.json` 发出一次 HTTPS 请求。它只在用户代理中发送程序版本，别无其他。如果有更新的版本，一条小提示会用一句话说明新内容，并提供**下载**；每个版本只提示一次。**下载**会按安装方式打开：snap 版打开 Snap Store，`.deb` 版打开最新的 `.deb`，Windows 版打开 Microsoft Store，其他情况打开网站的下载列表。在 Windows 上，提示会等到 Microsoft Store 提供新版本后才出现，这可能在发布几天之后。失败时不会有任何提示。

要停止检查，请取消勾选*帮助 ▸ 启动时检查更新*，或“选项”中的*启动时检查更新*。

## 卸载

使用*设置 ▸ 应用*，或安装文件夹中的卸载程序。它会显示一个未勾选的复选框 **Delete the library, the settings, the logs and the caches**（卸载程序只有英文）。保持不勾选并按 *OK* 只移除程序，因此重新安装不会丢失任何东西。各项内容的位置请参见[隐私](privacy.md#where-your-data-lives)。

## 从源代码运行

开发者可以在 Python 3.12 环境中运行 Euterpes；参见[开发](development.md)。
