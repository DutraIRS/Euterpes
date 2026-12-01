# Android 上的 Euterpes

Euterpes 通过将 Python 嵌入普通 Android 应用的 **Chaquopy**，运行于 Android 平板和手机：原生 Kotlin 与 Jetpack Compose 界面沿用桌面布局，并通过无 Qt 门面 [`euterpes.mobile`](../euterpes/mobile.py) 驱动桌面版使用的同一 Python 核心。原因见 [ADR 7](adr/007-android-with-chaquopy.md)。

## 状态（Alpha，平板优先，手机已开始）

2026 年 11 月 23 日在 1280 × 800 dp 横向平板模拟器上检查过浅色和深色：

- **窗口**与桌面版一致：页面侧栏（底部有“捐赠”和“选项”）、页面和底栏（播放、停止、25% 至 200% 速度、节拍器、小节与时间、声音）。
- **写谱：**功能区（“写谱”“记号”“乐谱”“视图”选项卡；右侧有新建、打开、保存、导入、录制和导出）、与桌面一致着色并带滑出标签的 LilyPond 文本，以及 Euterpes 自己制版在 2 cm 页边距 A4 纸上的乐谱：双指缩放、拖动滚动、适合页面、翻页和随播放移动的光标。与桌面版一致，乐谱始终使用浅色纸面。
- **编辑，与桌面版一致：**点选音符（显示强调色）后选择功能区符号：写谱选项卡的音符时值、休止符、临时记号、音高（上下移动音级或八度）、*添加音符*（在所选音后添加 C 至 B）和剪贴板；记号选项卡的奏法、装饰音、力度、渐变记号和文字；乐谱选项卡的速度、反复、踏板、谱号、调号（*其他调号…*列出全部三十种）和拍号。长按可查看符号名称。命令与桌面共用（`euterpes/core/lilypond/commands.py`）。撤销和重做始终位于顶部。文本面板也可编辑，停止输入后乐谱自动更新。
- **编辑或阅读：***编辑*（位于撤销旁）切换点选音符和阅读乐谱：非编辑状态下，单指任意移动并可惯性滚动，双指缩放，双击放大或回到纸张宽度，不选择任何内容。手机仅在编辑状态显示功能区选项卡。
- **新建和保存：**与桌面一致；“新建”从桌面短旋律开始；内置作品以副本打开，首次保存时询问标题并作为用户自己的作品保存在曲库*我的乐谱*中（包含图片），以后保存也写回该处。标题前的星号表示未保存更改，新建或打开作品前会询问是否保存。
- **导出：**与桌面相同，分别通过 Android 文件选择器询问位置：2 cm 页边距、带页码的 A4 PDF；单张高 PNG 或 SVG（SVG 内嵌字体轮廓和图片，无需字体）；MIDI；WAV（桌面加法合成器移植于 `Rendering.kt`）；MusicXML；以及 LilyPond 文本副本。菜单会列出 MP3 但说明无法写入，因为 Android 没有 MP3 编码器。
- **曲库：**首次启动时将内置作品复制到应用存储，目录树与桌面一致（时代、作者、作品）；点击作品查看详情，再点一次打开。
- **节拍器：**桌面摆锤。拖动指针杆设速度（握住时静音，放开后从当前位置起拍），点击可停止；30 至 250 BPM、每小节拍数、重音、打拍测速，与底栏为同一节拍器，任何页面打拍时都会显示小摆锤。
- **调音器：**与桌面一致：YIN 音高追踪器（Python 为 `euterpes/dsp/pitch.py`，Kotlin 为 `Listening.kt`）识别演奏音，指针显示与最近音或选定音之间的音分；参考音可持续或拨响，用于各乐器空弦或任意音，A4 范围 400 至 480 Hz。首次使用时 Android 请求麦克风权限，声音不保存。
- **全局麦克风静音：**位于底栏；静音时不再聆听。
- **选项：**与桌面一致的页面，包含六种主题、画面落后声音的延迟（0 至 500 ms：光标和所有节拍视图等待声音，可随节拍器以耳朵校准）、捐赠和程序信息。
- **节拍视图：**与桌面一致，除摆锤外还有拍点条、摆动球和圆圈（节拍器页面的*视图*）；点击可启动和停止。
- **图标：**由桌面的绘图 `tools/lyre.svg` 经 `tools/make_icon.py` 生成的自适应图标；启动器按形状遮罩，主题图标会为七弦琴着色。
- **手机：**（优先竖屏；窄于 600 dp 或低于 480 dp 时使用手机布局，平板旋转或手机展开后立即切换）：底部是写谱、练习、作曲、曲库和选项（≡），调音器和节拍器从控制栏打开；纤细顶栏显示页面名（写谱页为乐谱标题）、编辑、撤销、重做、文字和文件命令；写谱的功能区选项卡位于底部，点击面板覆盖底栏但仍可见乐谱和点选音符；可用文字替代乐谱；乐谱排在 100 mm 宽纸张上，以保持谱表大小并重排到屏幕。播放、停止、位置、调音器、节拍器、速度（菜单含节拍器开关）、麦克风和声音始终可见。曲库详情显示在树下，节拍器和调音器控件自动换行。

Android 尚未提供：功能区歌词和标题、拖动音符、同时选择多个音符、练习、作曲、桌面 SoundFont（播放使用 Android General MIDI 合成器）、MP3、调音器图表和会话摘要、导入、滚动和跟随模式、翻译，以及横屏手机布局（参见[手机](../android/PHONES.md)）。

## 构建

Gradle 项目位于 `android/`。

- 在 Android Studio 打开 `android/`，或使用 JDK 17+ 和 Android SDK（API 35）在其中运行 `gradlew assembleDebug`。Windows 可先执行 `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…`，再运行 `gradlew assembleDebug`。
- 构建会把仓库的 `euterpes` 包复制到应用中，排除 `ui/`、桌面适配器和命令行，并将 Bravura 字体和图标作为 Android 资源复制。
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` 可安装到设备或模拟器。若在手机模拟器上试平板布局，使用 `adb shell wm size 2560x1600` 和 `adb shell wm density 320`（运行 `wm size reset`、`wm density reset` 可恢复，应用运行时即切回手机布局）。

## 代码位置

| 部分 | 位置 |
|---|---|
| Kotlin 调用的门面（曲库、制版、MIDI、节拍器、调音器） | `euterpes/mobile.py` |
| 与桌面页面视图共享的页面布局 | `euterpes/core/engraving/pages.py` |
| Android 路径（`IS_ANDROID`、应用私有目录） | `euterpes/paths.py` |
| 窗口：侧栏、底栏、选项及布局 | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| 手机窗口：顶栏、底部页面和控制 | `Phone.kt` |
| 页面 | `WritePage.kt`、`LibraryPage.kt`、`MetronomePage.kt`、`TunerPage.kt` |
| 乐谱绘制与光标 | `ScoreView.kt`、`Engraving.kt` |
| 状态和 Python 调用 | `AppState.kt`、`Python.kt` |
| 声音：播放、打拍、参考音 | `Player.kt`、`Sound.kt` |
| 聆听：麦克风和 YIN | `Listening.kt`（测试在 `app/src/test/`） |
| 导出：PDF、PNG 绘制、SVG 字形轮廓、WAV 渲染 | `Exports.kt`、`Rendering.kt` |
| SVG 写入器（共享核心） | `euterpes/core/engraving/svg.py` |
| 桌面复制的颜色与控件 | `Theme.kt`、`Widgets.kt` |
| 门面测试 | `tests/test_mobile.py` |
