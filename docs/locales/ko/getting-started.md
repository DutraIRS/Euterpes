# 시작하기

Euterpes는 초기 단계의 데스크톱 소프트웨어입니다. 현재 Python 환경에서 실행하며 안정적인 공개 설치 프로그램은 없습니다. 작업 내용을 자주 저장하고 악보 파일의 백업을 보관하세요.

처음 실행할 때 [라이브러리](library.md)로 사용할 폴더를 고를 수 있습니다. 기본값은 *Documents\Euterpes\Library*이며 체험용 곡 10개가 들어갑니다. 이미 묻는 Windows 설치 프로그램을 사용했다면 이 단계는 건너뛰고 라이브러리를 즉시 채웁니다.

## 요구 사항

- Windows 10 이상, 64비트, 또는 64비트 Linux 데스크톱(Debian 13에서 확인함. Ubuntu 24.04 이상과 glibc 2.39 이상의 다른 배포판에서도 동작할 것입니다).
- Python 3.12 이상.
- 재생을 위한 오디오 출력 장치.
- LilyPond 2.24 이상은 선택 사항이며 LilyPond 기보 렌더링/미리보기에만 필요합니다. 신뢰할 수 없는 출처의 악보 파일은 주의해서 다루세요. LilyPond 파일에는 실행 가능한 Scheme 표현식이 포함될 수 있습니다.

Linux에서는 Debian이나 Ubuntu에 **Euterpes-Linux-amd64.deb**를 설치하거나(`sudo apt install ./Euterpes-Linux-amd64.deb`), **Euterpes-Linux-x86_64.tar.gz**를 원하는 곳에 풀고 `Euterpes/Euterpes`를 실행합니다. Flatpak을 지원하는 시스템에서는 릴리스에서 [**Euterpes-Linux-x86_64.flatpak**](https://github.com/DutraIRS/Euterpes/releases/latest/download/Euterpes-Linux-x86_64.flatpak)을 내려받아 `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`으로 이 로컬 파일을 설치한 뒤 `flatpak run io.github.dutrairs.euterpes`로 실행합니다. Flathub 패키지가 아닙니다. 소리를 내려면 PortAudio(`libportaudio2`)가 필요하며 .deb가 함께 설치합니다. 인쇄 품질의 악보 조판에는 `sudo apt install lilypond`. Flatpak은 홈 폴더를 읽고 오디오 장치를 사용할 수 있습니다.

## 소스에서 실행

저장소를 체크아웃한 디렉터리에서 환경을 만들고 선언된 요구 사항을 설치합니다.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

대신 테스트 스위트를 실행하려면 `.venv\Scripts\python -m pytest`를 사용하세요. 개발자용 린트, 포맷 및 타입 검사 명령은 [개발 환경 설정](development.md)에 있습니다.

## 악보 열기 및 편집

애플리케이션의 열기 명령으로 `.ly` 파일을 열거나 내장된 시작 악보를 사용하세요. 텍스트 편집기의 내용이 기준이며 악보 뷰는 그 텍스트를 파싱한 결과입니다. 원본을 편집하세요. 지원하지 않는 LilyPond 구문은 라이브 뷰에 올바르게 나타나지 않을 수 있습니다. [악보 텍스트](score-text.md)를 참고하세요.

트랜스포트 바에서 재생, 일시 정지 및 악보 이동을 할 수 있습니다. 메트로놈 컨트롤로 템포를 설정하거나 탭하여 측정하세요. 오디오 백엔드는 시스템에서 사용 가능한 오디오 장치에 따라 달라집니다. 소리가 나지 않으면 먼저 선택된 Windows 출력 장치와 애플리케이션 음량을 확인하세요.

## 현재 제한 사항

Euterpes는 베타입니다. 호환성은 문서화된 파서 부분집합으로 제한됩니다. OCR/OMR 변환, 전체 LilyPond 언어 편집, 마이크 피치 인식, 안내형 연습 모드는 로드맵 작업이며 이 빌드에서 제공된다는 약속이 아닙니다. 라이브 악보 뷰는 LilyPond의 출판 품질 기보 렌더링을 대체하지 않습니다.
