# 개발

## 설정

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(Linux와 macOS에서는 `.venv/bin/python`.) Python 3.12 이상이 필요합니다. 모든 것이 `.venv` 안에 설치되며, 시스템 Python에는 아무것도 들어가지 않습니다.

소스 트리에서 스캔을 가져오려면 `.venv\Scripts\python tools\fetch_engines.py`를 한 번 실행하세요. homr가 음악을 읽는 모델 세 개와 RapidOCR가 글자를 읽는 모델 세 개를 `engines/homr`로 받아 오며, SHA-256이 맞지 않는 것은 거부합니다. 패키징 스크립트는 빌드하기 전에 이를 실행합니다.

Linux에서는 먼저 시스템 패키지 두 개가 필요합니다. `python-rtmidi`에는 Linux wheel이 없어 설치 중에 컴파일되므로 ALSA 헤더가, 소리를 내려면 PortAudio가 필요합니다(Debian과 Ubuntu:
`sudo apt install libasound2-dev libportaudio2`). `bash packaging/build-linux.sh`는 앱 폴더, `.tar.gz`, `.deb`를 빌드하고, `packaging/make_appimage.sh`는 그 폴더를 AppImage로 만듭니다.

## 실행

```
.venv\Scripts\python -m euterpes            # 앱
.venv\Scripts\python -m euterpes piece.ly   # 파일 열기
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test`는 창 없이 모든 부분이 import되고 동작하는지 확인합니다. 빌드는 패키징된 프로그램에서 이를 실행합니다.

## 검사

커밋할 때마다 먼저 다음을 모두 실행하세요. CI도 같은 묶음을 실행합니다.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**: 분기 커버리지(기준: 85퍼센트, `euterpes/core`는 90퍼센트)를 포함한 단위, 속성(Hypothesis), 골든, 아키텍처, 계약 테스트. 테스트는 패키지 구조를 따릅니다. `core/model.py`의 테스트는 `tests/core/test_model.py`입니다. 공용 악보 빌더는 `tests/builders.py`에, 포트의 가짜 구현은 `tests/fakes.py`에 있습니다. UI 테스트는 오프스크린으로 실행됩니다.
- **ruff**: 독스트링 규칙(Google 스타일)과 함수별 복잡도 상한 10을 적용하는 린트.
- **mypy**: `euterpes/core`, `euterpes/services`, `euterpes/mobile.py`에 대한 엄격 검사.

CI는 요구 사항의 알려진 취약점도 검사하고(`pip-audit`), Kotlin 단위 테스트와 함께 Android 앱을 빌드합니다([Android의 Euterpes](android.md#building) 참고).

마크: `-m "not lilypond"`는 LilyPond가 필요한 테스트를 건너뛰고, `-m hardware`는 실제 장치가 필요한 테스트만 실행합니다.

`tests/test_architecture.py`가 계층 규칙을 강제합니다. import를 추가한 뒤에는 꼭 실행하세요.

### 테스트만이 아니라 실제 창에서 확인하기

테스트가 모두 통과해도 사람이 보는 화면에 대해서는 증명하는 것이 거의 없습니다. 많은 UI 테스트는 화면이 아니라 숫자를 확인합니다. 기능은 실제 창에서 직접 조작하고 눈으로 확인했을 때 비로소 동작한다고 봅니다.

- **읽을 수 있는 오프스크린 스크린샷**에는 `QT_QPA_PLATFORM=offscreen`과 `QT_QPA_FONTDIR=C:/Windows/Fonts`가 모두 필요합니다. 둘째가 없으면 모든 글자가 빈 상자로 나옵니다.
- **자신의 설정은 절대 건드리지 마세요.** Qt를 import하기 전에 `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini`와 `LOCALAPPDATA=<scratch>/local`을 설정하세요. 테스트 스위트와 `tools/screenshots.py`는 이미 그렇게 합니다.
- **사람처럼 조작하세요.** `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`를 만들어 표시하고, 실제 위젯에 `QTest`로 클릭과 키를 보냅니다. 재생은 `clock.advance(dt)`와 `window._tick()`으로 진행합니다. 세션의 텍스트와 `RecordingSynth`가 재생을 요청받은 내용을 읽어 본 다음, `window.grab()`을 저장해 눈으로 확인하세요.
- **경계를 시험하세요.** 두 보표, 화음, 쉼표, 붙임줄, 잇단음표, 첫 음표와 마지막 음표, 페이지·스크롤·따라 보기 모드, 확대/축소, 다른 테마, 라이브러리의 큰 곡, 실행 취소와 다시 실행.

## 디스크에 저장되는 것

첫 베타인 0.9.0에서 고정되었습니다. 이후의 모든 버전은 이것들을 읽으며, 바꾸려면 마이그레이션이 필요합니다.
하나라도 깨지면 `tests/test_formats.py`가 실패합니다.

| 무엇 | 어디에 | 버전 |
|---|---|---|
| 악보 | `.ly` 파일 | LilyPond 자체 형식 |
| 라이브러리의 곡 | 곡 이름을 딴 폴더 안, 악보 옆의 `metadata.json` | `format`, 1(없으면 1). 다른 프로그램이 추가한 필드는 유지 |
| 녹음된 연주 | `take.json`과 `microphone.wav` | `format`, 1 |
| 연습 기록 | `practice-progress.json` | `version`, 1. 더 나중 버전의 파일은 그대로 두고, 읽을 수 없는 파일은 `.unreadable`로 이름을 바꿈 |
| 환경 설정 | QSettings: `euterpes/settings.py`의 키 | 키를 없애거나 종류를 바꾸지 않음 |

악보, 메타데이터, 연습 기록은 `core.files.write_safely`로 씁니다. 전부 쓰이거나, 전혀 쓰이지 않습니다.

## 도구

| 도구 | 하는 일 |
|---|---|
| `tools/screenshots.py <folder>` | 실제 프로그램의 모든 페이지를 밝은 테마와 어두운 테마로 PNG 파일에 렌더링합니다. |
| `tools/build_site.py` (`python -m tools.build_site`) | `docs/`와 웹사이트를 `website/`로 렌더링합니다. |
| `tools/fetch_engines.py` | homr와 그 글자 판독기의 모델을 SHA-256으로 고정해 `engines/`로 받습니다. |
| `tools/accuracy/benchmark.py train` (또는 `test --at COMMIT`) | 인쇄된 악보 가져오기의 벤치마크를 읽습니다. 학습 세트 하나와 테스트 세트 하나가 있으며(`tools/accuracy/benchmark.json`), 각각 실제 인쇄본의 스캔, 합성 곡, Mutopia PDF로 이루어집니다. 뒤의 둘은 스캔으로도, PDF 자체의 기호로도 읽습니다. 각 곡은 별도의 프로세스에서 읽고 읽자마자 저장하므로, 중단된 실행은 멈춘 곳에서 이어집니다. `--at COMMIT`은 어떤 커밋의 프로그램으로 읽고, `--compare`는 두 열을 곡별로 나란히 놓습니다. 테스트 세트는 닫혀 있습니다. 릴리스 때만, 커밋된 프로그램으로 읽으며, 그 곡 이름은 밝히지 않습니다. |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | 학습 세트의 한 곡 또는 한 종류의 곡과, 읽기가 놓치거나 지어낸 것. |
| `tools/accuracy/accuracy_table.py` | `ACCURACY-TABLE.csv`에 보관된 각 열의 최신 수치를 출력합니다. `benchmark.py`를 실행하면 읽은 열이 거기에 기록됩니다. |
| `tools/accuracy/release_record.py VERSION RUN` | 릴리스가 읽은 결과를 공개합니다: `tools/accuracy/releases/VERSION.json`과 `ACCURACY.md`. 수치가 이전 릴리스보다 낮으면 거부합니다. |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | 벤치마크용 새 곡: 시드에서 무작위로 작곡하고 LilyPond로 조판한 음악으로, 한 번도 고치는 데 쓰지 않은 곡으로 읽기를 시험하기 위한 것입니다. |
| `tools/i18n.py extract`, `check`, `merge`, `rename` | 인터페이스 텍스트를 `messages.json`에 모으고, 빠졌거나 오래되었거나 깨진 번역을 알려 주고, JSON 파일의 번역을 더하고, 고쳐 쓴 텍스트의 번역을 유지합니다. |
| `tools/make_icon.py`, `make_smufl_subset.py` | 아이콘과 음악 글꼴 부분 집합. |

문서는 `docs/`에, 번역은 `docs/locales/<code>/`에 있습니다. 사이트는 생성되는 것이며 `main`이 바뀔 때마다 `docs/`에서 다시 빌드됩니다(`.github/workflows/pages.yml`). 다만 `main`의 버전이 아직 공개되지 않은 동안에는 빌드되지 않고, 공개될 때 빌드됩니다. 생성된 HTML을 손으로 편집하지 말고, 문서를 바꿀 때는 다시 빌드한 `website/`를 함께 커밋하세요. 코드와 테스트가 보여 주는 내용만 쓰세요.

## Windows 패키지 빌드

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

이 스크립트는 테스트를 실행하고, PyInstaller 폴더, 휴대용 zip(`dist\Euterpes-Portable.zip`), Inno Setup 설치 프로그램(`dist\Euterpes-Setup.exe`, Inno Setup 6 필요)을 빌드한 뒤, 패키징된 프로그램의 `--self-test`를 실행합니다. `Euterpes.exe` 옆에 `euterpes-cli.exe`도 함께 넣습니다.

## 설치 프로그램 테스트

빌드한 뒤:

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

이 스크립트는 여러분의 Euterpes를 절대 건드리지 않습니다. `dist\Euterpes`에서 다른 이름(*EuterpesProbe*: 자체 제거 항목, 설정 키, 데이터 폴더를 가짐)으로 시험용 설치 프로그램을 만들어 임시 폴더에 자동 설치하고, 그 폴더에 설정을 둔 채 설치된 프로그램의 자체 테스트를 실행하며, 시작 메뉴 바로 가기와 제거 항목을 확인하고, 제거한 뒤 남기기로 한 것 외에는 아무것도 남지 않았는지 확인합니다. `-DeleteData`를 주면 제거 프로그램이 버려도 되는 라이브러리, 시험용 설정, 데이터 폴더를 삭제합니다. `-Interactive`를 주면 제거가 제거 프로그램 자체의 창을 거칩니다. `packaging\test_data_form.py`가 "완전히 제거하시겠습니까?"에 답하고, 데이터 양식이 체크 상자가 비어 있는 상태로 열리는지 확인하고, `-DeleteData`라면 체크한 뒤 확인을 누르고, 양식의 그림을 저장하고, 마지막 메시지를 닫습니다. 창 메시지를 보낼 뿐 마우스는 움직이지 않지만, 창이 잠깐 보입니다. 마지막에 스크립트는 실제 설정을 시작할 때 떠 둔 사본과 비교해, 바뀌었으면 실패합니다. 로그와 양식의 그림은 임시 폴더에 남습니다. `-Soundfont light|standard|best`는 사운드폰트 다운로드도 테스트합니다.

## 모듈 살펴보기

기능을 추가하면 보통 다음 순서로 손대게 됩니다.

1. `core/`: 도메인 로직과 단위 및 속성 테스트.
2. `services/`: 로직을 조합하는 유스케이스와, 테스트의 가짜 구현.
3. `adapters/`: 실제 하드웨어나 프로그램, 그리고 가짜 구현에 대한 계약 테스트.
4. `ui/`: 오프스크린으로 테스트하는 위젯.
5. `docs/`와 `CHANGELOG.md`.

[아키텍처](architecture.md)를 참고하세요.
