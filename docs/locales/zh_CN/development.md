# 开发

## 设置环境

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

（Linux 和 macOS：`.venv/bin/pip`。）

需要 Python 3.12 或更高版本。所有内容均安装在 `.venv` 中；不会安装到系统 Python。

## 运行

```
.venv\Scripts\python -m euterpes
```

## 检查

每次提交前都运行以下全部检查；CI 运行完全相同的一组命令。

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest：单元、属性（Hypothesis）、黄金样例、架构和契约测试，并统计分支覆盖率（门槛：总体 85%，`core` 中 90%）。
- ruff：lint 检查，包含文档字符串规则，函数复杂度上限为 10。
- mypy：严格模式，检查 `euterpes/core` 和 `euterpes/services`。

标记：`lilypond` 测试仅在安装了 LilyPond 的环境运行；`hardware` 测试需要真实设备，仅在通过 `-m hardware` 选择时运行。

文档源文件位于 `docs/`，静态 Rational Web 网站由这些 Markdown 页面生成。使用 `.venv\Scripts\python -m tools.build_site` 重新生成；文档或网站变更时，将生成的 `website/` 目录一并提交。不要手动编辑生成的 HTML。Pages 工作流会在重新构建后部署 `website/`。贡献内容应仅声称代码和测试已验证的功能；项目计划不是功能清单。

## 目录结构

参阅 [architecture.md](architecture.md)。新贡献者最需要牢记的一条规则：`core/` 只能使用标准库，各层只能导入 `tests/test_architecture.py` 允许的内容。

## 模块开发流程

添加功能通常依次涉及：

1. `core/` — 领域逻辑及其单元测试、属性测试。
2. `services/` — 组合该逻辑的用例，并在测试中使用伪实现。
3. `adapters/` — 真实硬件或外部程序，并针对伪实现编写契约测试。
4. `ui/` — 控件，在 offscreen 模式下测试。
5. `docs/` 和 `CHANGELOG.md`。

## 构建 Windows 安装包

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

生成 PyInstaller 文件夹、便携 ZIP、Inno Setup 安装程序和 MSIX 包；每种产物都通过打包程序的 `--self-test` 进行检查。
