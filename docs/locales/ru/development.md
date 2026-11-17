# Разработка

## Настройка

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(В Linux и macOS: `.venv/bin/pip`.)

Требуется Python 3.12 или новее. Всё устанавливается в `.venv`; системный Python не затрагивается.

## Запуск

```
.venv\Scripts\python -m euterpes
```

## Проверки

Запускайте все эти проверки перед каждым коммитом; CI выполняет тот же набор.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: модульные, property-тесты (Hypothesis), golden-, архитектурные и контрактные тесты с покрытием ветвей (порог: 85% в целом, 90% в `core`).
- ruff: линтинг с правилами для docstring и ограничением сложности функции 10.
- mypy: строгая проверка `euterpes/core` и `euterpes/services`.

Метки: тесты `lilypond` запускаются только там, где установлен LilyPond; для тестов `hardware` требуется реальное устройство, они запускаются только при выборе `-m hardware`.

Исходники документации находятся в `docs/`, статический сайт Rational Web генерируется из этих страниц Markdown. Пересоберите его командой `.venv\Scripts\python -m tools.build_site`; добавляйте полученное дерево `website/` в коммит вместе с изменениями документации или сайта. Не редактируйте сгенерированный HTML вручную. Процесс Pages публикует `website/` после пересборки. Вклад должен описывать только функции, подтверждённые кодом и тестами; план проекта — не перечень функций.

## Структура

См. [architecture.md](architecture.md). Главное правило для новых участников: `core/` использует только стандартную библиотеку, а каждый слой может импортировать лишь то, что разрешено в `tests/test_architecture.py`.

## Пошаговый обзор модуля

Добавление функции обычно затрагивает по порядку:

1. `core/` — логику предметной области с модульными и property-тестами.
2. `services/` — сценарий использования, который её объединяет, с подменами в тестах.
3. `adapters/` — реальное оборудование или внешнюю программу с контрактными тестами относительно подмены.
4. `ui/` — виджеты, тестируемые в режиме offscreen.
5. `docs/` и `CHANGELOG.md`.

## Сборка пакетов Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Создаёт каталог PyInstaller, переносимый ZIP, установщик Inno Setup и пакет MSIX; каждый проверяется параметром `--self-test` упакованной программы.
