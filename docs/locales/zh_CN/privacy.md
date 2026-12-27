# 隐私

## 哪些数据会离开电脑

**除一次小型更新检查和你主动请求的下载外，没有任何数据。** Euterpes 没有账号、遥测或广告，工作时也不会从互联网加载内容。它可能发出的全部网络请求如下：

| 时机 | Euterpes 联系 | 发送内容 |
|---|---|---|
| 启动约 4 秒后（可关闭） | `https://dutrairs.github.io/Euterpes/version.json` | 一次 HTTPS 文件请求，带 `User-Agent: Euterpes/<version>` 头；不含乐谱、设置或标识符，失败静默忽略。 |
| 点击网页链接、**捐赠**、*帮助 ▸ 文档*或更新提示中的**下载** | 浏览器打开页面 | Euterpes 不发送任何内容。 |
| 在错误窗口选择**在 GitHub 上报告…** | 浏览器打开带标题的空白新议题表单 | 你自行粘贴报告并提交前不会发送任何内容。 |
| 安装时在 Sound 页选择了 SoundFont | GitHub；Best 则为 OSU Open Source Lab 的 MuseScore 镜像 | 仅通过 HTTPS 下载该文件，不发送任何关于你或电脑的信息。 |
| 在*选项 ▸ 声音*的免费 SoundFont 旁按**下载** | 安装程序提供的三种使用与安装程序相同的地址；趣味音色库来自 GitHub 或 Internet Archive | 一次带 `User-Agent: Euterpes/<version>` 头的 HTTPS 下载；仅在 SHA-256 校验正确后保留，不发送关于你或电脑的信息。 |
| 你添加了 LaTeX 文本块，但找不到 LaTeX 程序，并同意下载 Tectonic（Windows） | GitHub，下载一个固定版本的 Tectonic | 一次 HTTPS 下载，仅在 SHA-256 校验正确后保留。Tectonic 第一次排版文本块时，会自行从互联网获取所需的 TeX 宏包。 |

取消*帮助 ▸ 启动时检查更新*（或“选项”中同名选项）可停止更新检查，此后 Euterpes 不会主动发起网络请求。

Android 上没有更新检查：应用只在下载你于*选项 ▸ 声音*中选择的音色库时联网，其中的网页链接会在浏览器中打开。

LilyPond、homr、它的文字识别程序、LaTeX 程序和你的音色库都在**本机**运行或读取，处理内容绝不会上传。

## 麦克风

麦克风只在调音器、练习（包括其中的各项练习）或录制功能正在聆听时打开。声音到达后会立即分析音高，**绝不会发送**，也不会写入日志。只有一种情况会保存：在“练习”页面勾选**录制本次练习**并使用麦克风演奏。此时录音会保存在 `Documents\Euterpes\Recordings`，直到你通过*录音…⁠*或手动删除。录制为乐谱时，所演奏的音符只保留在内存中；由这些音符写成的乐谱，保存还是丢弃由你决定。

底栏有两个全局开关：**麦克风**开关会让所有请求都无法打开麦克风，**声音**开关会使整个程序静音。其状态会被记住。

## 数据存放位置

| 内容 | 位置 |
|---|---|
| 你的乐谱 | 你保存它们的位置。 |
| Android 上有未保存更改的乐谱 | 应用的私有存储（不纳入备份），直到你保存或丢弃它。 |
| 曲库中每部作品的 LilyPond、MIDI、PDF、音频和 `metadata.json` | 你选择的文件夹，默认是 *Documents\Euterpes\Library*。 |
| 偏好设置和冒险进度 | 注册表 `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`。 |
| 接下来练习什么 | `%LOCALAPPDATA%\Euterpes` 中的 `practice-progress.json`。只保存计数，绝不保存你演奏的音符或作品名，最多记住 200 部作品。**清除我的历史记录**会删除它。 |
| 日志 | `%LOCALAPPDATA%\Euterpes\Logs`，约 1 MB 时轮换，保留四个文件；只记录错误，不记录音乐。 |
| 你下载的音色库，以及你选择*保留副本*添加的 SoundFont 副本 | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Tectonic（如果你让 Euterpes 下载它） | `%LOCALAPPDATA%\Euterpes\Tools` |
| 乐谱文本副本 | 每个导出文件（PDF、图片、MIDI、MusicXML、音频）的内部，以便再次打开时完整恢复。接收文件的人也会获得副本，包含注释；可在*选项 ▸ 常规*关闭（[详情](import-export.md#每个文件中的乐谱副本)）。 |

错误窗口会显示完整回溯。**复制报告**会将其写入剪贴板，并把主目录显示为 `~`，避免分享用户名。

## 乐谱文件安全

`.ly` 文件可以包含 Scheme 代码。Euterpes 自己的读取器绝不会运行它。LilyPond 排版时会以你拥有的电脑权限运行代码（LilyPond 自 2.23.12 版后不再提供安全模式），因此 Euterpes 会在排版包含 `\include` 或 Scheme 的乐谱前询问，并在有时限的临时文件夹中运行 LilyPond。参见 [LilyPond 排版](lilypond.md#安全)。

## 删除全部数据

移除程序后，卸载程序会显示一个未勾选的复选框 **Delete the library, the settings, the logs and the caches**（卸载程序只有英文）。保持不勾选并按 *OK* 只移除程序；先勾选再按，还会删除曲库文件夹、设置、日志和本地数据。静默卸载（`/VERYSILENT`）默认保留数据，除非添加 `/DELETEDATA`。手动删除时，请移除曲库文件夹、`%LOCALAPPDATA%\Euterpes` 和上述注册表项。
