# 开发

## 设置环境

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

（Linux 和 macOS：`.venv/bin/python`。）需要 Python 3.12 或更高版本。所有内容均安装在 `.venv` 中；不会安装到系统 Python。

要从源码树导入扫描稿，请运行一次 `.venv\Scripts\python tools\fetch_engines.py`：它会把 homr 读取乐谱所用的三个模型和 RapidOCR 读取文字所用的三个模型下载到 `engines/homr`，SHA-256 不匹配的一律拒绝。打包脚本在构建前会先运行它。

在 Linux 上，需要先安装两个系统软件包：ALSA 头文件（因为 `python-rtmidi` 没有 Linux
wheel，会在安装时编译），以及用于声音的 PortAudio（Debian 和 Ubuntu：
`sudo apt install libasound2-dev libportaudio2`）。`bash packaging/build-linux.sh` 会构建应用
文件夹、`.tar.gz` 和 `.deb`；`packaging/make_appimage.sh` 会把该文件夹制作成 AppImage。

## 运行

```
.venv\Scripts\python -m euterpes            # 启动程序
.venv\Scripts\python -m euterpes piece.ly   # 打开文件
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` 会在不打开窗口的情况下检查每个部分能否导入并正常工作。构建过程会对打包后的程序运行它。

## 检查

每次提交前都运行以下全部检查；CI 运行同一组检查。

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**：单元、属性（Hypothesis）、黄金样例、架构和契约测试，并统计分支覆盖率（门槛：85%，`euterpes/core` 为 90%）。测试目录与软件包一一对应：`core/model.py` 的测试是 `tests/core/test_model.py`。共享的乐谱构建器在 `tests/builders.py` 中；端口的伪实现在 `tests/fakes.py` 中。UI 测试在屏幕外运行。
- **ruff**：lint 检查，包含文档字符串规则（Google 风格），每个函数的复杂度上限为 10。
- **mypy**：严格模式，检查 `euterpes/core`、`euterpes/services` 和 `euterpes/mobile.py`。

CI 还会审计依赖中的已知漏洞（`pip-audit`），并构建 Android 应用、运行其 Kotlin 单元测试（参见[Android 版 Euterpes](android.md#构建)）。

标记：`-m "not lilypond"` 跳过需要 LilyPond 的测试；`-m hardware` 只运行需要真实设备的测试。

`tests/test_architecture.py` 负责强制执行分层规则。每次添加导入后都要运行它。

### 在真实窗口中检查，而不只是在测试中

测试全部通过，并不能说明人眼看到的是什么：许多 UI 测试检查的是数字，而不是屏幕。只有在真实窗口中实际操作并亲眼看过之后，一项功能才算可用。

- **可读的屏幕外截图**需要同时设置 `QT_QPA_PLATFORM=offscreen` 和 `QT_QPA_FONTDIR=C:/Windows/Fonts`；缺少后者，每个字母都会显示为空方框。
- **绝不要动你自己的偏好设置：** 在导入 Qt 之前设置 `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` 和 `LOCALAPPDATA=<scratch>/local`。测试套件和 `tools/screenshots.py` 已经这样做了。
- **像用户那样操作：** 构建 `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`，显示它，并对真实控件使用 `QTest` 的单击和按键。用 `clock.advance(dt)` 和 `window._tick()` 推进播放。读回会话的文本以及 `RecordingSynth` 被要求播放的内容，然后保存 `window.grab()` 并查看。
- **试试边界情况：** 两个谱表、和弦、休止符、延音线、连音、第一个和最后一个音符、分页、滚动和跟随模式、缩放、其他主题、曲库中的大型乐曲、撤销和重做。

## 磁盘上的内容

自第一个测试版 0.9.0 起冻结：之后的每个版本都能读取这些内容，任何改动都需要迁移。
其中任何一项被破坏时，`tests/test_formats.py` 都会失败。

| 内容 | 位置 | 版本 |
|---|---|---|
| 乐谱 | `.ly` 文件 | LilyPond 自身的版本 |
| 曲库中的乐曲 | 乐谱旁的 `metadata.json`，位于以乐曲命名的文件夹中 | `format`，1（没有该字段的文件视为 1）；他人添加的字段会被保留 |
| 录制的练习 | `take.json` 和 `microphone.wav` | `format`，1 |
| 练习历史 | `practice-progress.json` | `version`，1；更新版本的文件保持不动，无法读取的文件重命名为 `.unreadable` |
| 偏好设置 | QSettings：`euterpes/settings.py` 中的键 | 不删除任何键，也不改变其类型 |

乐谱、元数据和练习历史都通过 `core.files.write_safely` 写入：要么完整写入，要么完全不写。

## 工具

| 工具 | 作用 |
|---|---|
| `tools/screenshots.py <folder>` | 将真实程序的每个页面以浅色和深色渲染为 PNG 文件。 |
| `tools/build_site.py`（`python -m tools.build_site`） | 将 `docs/` 和网站渲染到 `website/`。 |
| `tools/fetch_engines.py` | 将 homr 及其文字识别器的模型（以 SHA-256 固定）下载到 `engines/`。 |
| `tools/accuracy/benchmark.py train` (或 `test --at COMMIT`) | 读取印刷乐谱导入的基准测试：一个训练集和一个测试集（`tools/accuracy/benchmark.json`），各由真实印刷品的扫描件、合成乐曲和 Mutopia 的 PDF 组成，后两种既作为扫描件读取，也从 PDF 自身的符号读取。每首乐曲在单独的进程中读取，读完立即保存，因此中断的运行会从原处继续。`--at COMMIT` 用某次提交的程序读取，`--compare` 按乐曲并排列出两列。测试集是封闭的：只在发布版本时、用已提交的程序读取，且不指名其中任何乐曲。 |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | 训练集中的一首或一类乐曲，以及读取时漏掉或凭空添加的内容。 |
| `tools/accuracy/accuracy_table.py` | 输出保存在 `ACCURACY-TABLE.csv` 中的每一列的最新数字：每次运行 `benchmark.py` 都会把它读取的各列写入其中。 |
| `tools/accuracy/release_record.py VERSION RUN` | 发布某个版本的读取结果：`tools/accuracy/releases/VERSION.json` 和 `ACCURACY.md`。若有数字低于上一个版本，它会拒绝。 |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | 基准测试用的新乐曲：由种子随机作曲并由 LilyPond 制谱的音乐，使读取器在从未用来修正它的乐曲上接受检验。 |
| `tools/i18n.py extract`、`check`、`merge`、`rename` | 将界面文字收集到 `messages.json`；报告缺失、过时和损坏的翻译；加入 JSON 文件中的翻译；保留改写后文字的翻译。 |
| `tools/make_icon.py`、`make_smufl_subset.py` | 图标，以及音乐字体子集。 |

文档位于 `docs/`；译文位于 `docs/locales/<code>/`。网站是生成的，每当 `main` 变化时都会从 `docs/` 重新构建（`.github/workflows/pages.yml`）；但在 `main` 上的版本尚未发布时不会构建，要等到它发布时才构建。不要手动编辑生成的 HTML，文档变更时请把重新构建的 `website/` 一并提交。只陈述代码和测试能证明的内容。

## 构建 Windows 软件包

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

它会运行测试，构建 PyInstaller 文件夹、便携 zip（`dist\Euterpes-Portable.zip`）和 Inno Setup 安装程序（`dist\Euterpes-Setup.exe`，需要 Inno Setup 6），并运行打包程序的 `--self-test`。它还会在 `Euterpes.exe` 旁附带 `euterpes-cli.exe`。

## 测试安装程序

构建之后：

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

该脚本绝不会触碰你自己的 Euterpes。它会用 `dist\Euterpes` 以另一个名称构建一个探测安装程序（*EuterpesProbe*：有自己的卸载条目、设置键和数据文件夹），将其静默安装到一个临时文件夹，在该文件夹中使用其设置运行已安装程序的自检，检查“开始”菜单快捷方式和卸载条目，然后卸载，并检查除应保留的内容外没有任何残留。使用 `-DeleteData` 时，卸载程序会删除一个用后即弃的曲库、探测程序的设置及其数据文件夹。使用 `-Interactive` 时，卸载会经过卸载程序自己的窗口：`packaging\test_data_form.py` 回答“完全删除？”，检查数据表单打开时其复选框未勾选，在 `-DeleteData` 时勾选它，按“确定”，保存表单的截图并关闭最后的消息。它发送窗口消息，从不移动鼠标，不过这些窗口会短暂显示。最后，脚本会将你的真实设置与开始时保存的副本进行比较，如有变化则失败。日志和表单截图保留在临时文件夹中。`-Soundfont light|standard|best` 还会测试音色库下载。

## 模块开发流程

添加功能通常依次涉及：

1. `core/`：领域逻辑，附单元测试和属性测试。
2. `services/`：组合该逻辑的用例，在测试中使用伪实现。
3. `adapters/`：真实硬件或外部程序，附针对伪实现的契约测试。
4. `ui/`：控件，在屏幕外测试。
5. `docs/` 和 `CHANGELOG.md`。

参见[架构](architecture.md)。
