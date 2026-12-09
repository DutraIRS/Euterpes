# 시작하기

## 요구 사항

- Windows 10 이상, 64비트, 또는 64비트 Linux 데스크톱(Debian 13에서 테스트함. Ubuntu 24.04 이상과 glibc 2.39 이상의 다른 배포판에서도 동작할 것입니다).
- 소리 출력 장치.
- 선택 사항: [연습](practice.md)과 [녹음](recording.md)에 쓸 MIDI 키보드나 마이크.
- 선택 사항: 인쇄 품질의 조판에 쓸 [LilyPond](https://lilypond.org/) 2.24 이상.

## 설치

1. [최신 릴리스](https://github.com/DutraIRS/Euterpes/releases/latest)에서 **Euterpes-Setup.exe**를 내려받아 실행합니다. 또는 **Euterpes-Portable.zip**의 압축을 풀고 `Euterpes.exe`를 실행합니다.
2. 설치 프로그램은 내려받을 사운드폰트(받지 않아도 됩니다)와 곡을 모아 둘 **라이브러리**의 위치(다른 폴더를 고르지 않으면 *Documents\Euterpes\Library*)를 묻습니다. [라이브러리](library.md#choose-where-it-lives)를 참고하세요. 자동 설치에는 `/LIBRARY=<folder>`와 `/SOUNDFONT=light|standard|best|none`을 쓸 수 있습니다.
3. 설치 프로그램은 바탕 화면 아이콘을 만들고 `.ly` 파일을 Euterpes에 연결할 수도 있으므로, 두 번 클릭하면 파일이 열립니다. Euterpes는 창을 하나만 씁니다. 실행 중에 연 파일은 그 창으로 가며, 창은 먼저 변경 내용을 저장할지 묻고 앞으로 나옵니다.

모든 패키지는 [최신 릴리스](https://github.com/DutraIRS/Euterpes/releases/latest)에 있으며, 각 패키지의 SHA-256 체크섬은 `SHA256SUMS.txt`에 있습니다.

| 패키지 | 대상 | 방법 |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 및 11, 64비트 | 실행합니다. 위와 같이 사운드폰트와 라이브러리를 묻습니다. |
| **Euterpes-Portable.zip** | 설치 없이 쓰는 Windows | 아무 곳에나 압축을 풀고 `Euterpes.exe`를 실행합니다. 설정과 로그는 설치 프로그램과 마찬가지로 `%LOCALAPPDATA%\Euterpes`에 저장되며, 처음 실행할 때 라이브러리를 둘 곳을 묻습니다. |
| **Microsoft Store** | Windows | Store에서 받으세요. Store가 최신 상태로 유지해 줍니다. |
| **Euterpes-Linux-amd64.deb** | Debian 및 Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | 모든 64비트 Linux | 아무 곳에나 풀고 `Euterpes/Euterpes`를 실행합니다. |
| **Euterpes-Linux-x86_64.flatpak** | Flatpak이 있는 모든 Linux | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak` 후 `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | snapd가 있는 모든 Linux | `sudo snap install euterpes` 또는 [Snap Store](https://snapcraft.io/euterpes)에서 설치합니다. 자동으로 업데이트됩니다. |

소리를 내려면 PortAudio(`libportaudio2`)가 필요하며 .deb가 함께 설치합니다. 인쇄 품질의 조판에는 `sudo apt install lilypond`를 쓰세요. Flatpak은 홈 폴더를 읽고 소리 장치를 사용할 수 있으며, snap은 인터페이스 플러그를 통해 같은 권한을 요청합니다.

Euterpes는 계정도 인터넷도 필요하지 않습니다.

## 처음 실행

**이런 화면이 보여야 합니다.** *세이킬로스의 비문*이 열린 기보 페이지입니다. 왼쪽에는 LilyPond 텍스트, 오른쪽에는 오선, 아래쪽에는 재생 막대가 있습니다.

다음 두 가지는 한 번만 제안됩니다.

- **라이브러리 선택.** [라이브러리](library.md)로 쓸 폴더를 고릅니다. 기본값은 *Documents\Euterpes\Library*입니다. 체험용 곡 10개가 그곳에 들어갑니다. 이미 위치를 물은 Windows 설치 프로그램으로 설치했다면 이 단계는 건너뛰고 라이브러리가 곧바로 채워집니다.
- **오르페우스의 여정.** 프로그램을 기능 하나씩 가르쳐 주는 짧은 모험입니다. *모험 시작* 또는 *나중에*를 고르세요. 원할 때 언제든 **도움말** 메뉴에서 시작할 수 있습니다.

## 창

왼쪽의 레일에서 페이지를 고릅니다.

| 페이지 | 단축키 | 용도 |
|---|---|---|
| 기보 | Ctrl+1 | 텍스트와 오선. |
| 연습 | Ctrl+2 | 내 파트 연주하기. |
| 튜너 | Ctrl+3 | 악기 조율하기. |
| 메트로놈 | Ctrl+4 | 흔들리는 진자와 함께 울리는 클릭. |
| 라이브러리 | Ctrl+5 | 내 곡. |

레일 아래에는 **후원**(Euterpes는 무료이며, 후원을 누르면 Ko-fi가 열립니다)과 **옵션**(Ctrl+,)이 있습니다.

아래쪽 막대에는 재생, 정지, 빠르기, 메트로놈 버튼, 마이크와 소리 스위치, 텍스트의 문제 개수가 있습니다.

## 악보 열기

**Ctrl+O**를 누르고 `.ly` 파일을 고르세요. 파일을 지정해 Euterpes를 시작할 수도 있습니다: `Euterpes.exe piece.ly`. 탐색기나 파일 관리자에서 파일을 창으로 끌어다 놓아도 됩니다. `.ly` 파일은 열리고, 그 밖의 파일(MusicXML, MIDI, 녹음, 스캔한 페이지)은 가져옵니다. 다른 종류의 파일을 들여오려면 [가져오기와 내보내기](import-export.md)를 참고하세요.

저장하려면 **Ctrl+S**를 누르세요. Euterpes는 보이는 텍스트를 그대로 저장합니다. Euterpes가 파일을 읽은 뒤에 다른 프로그램이 파일을 변경했다면 먼저 확인을 요청하며, 그 버전은 다른 이름으로 같은 위치에 보관됩니다.

## 테마와 언어

*보기 ▸ 프로그램 테마*(또는 옵션)에서 Windows 설정 따름(Linux에서는 시스템 설정 따름), 밝게, 어둡게, 세피아, 한밤중, 검정, 고대비를 고를 수 있습니다. 선택은 기억됩니다. *옵션 ▸ 일반 ▸ 언어*에서 언어를 고르면 다음 시작부터 적용되고, *옵션 ▸ 접근성*에서는 프로그램 전체의 크기를 100~200%로 정합니다. 옵션에는 *편집기의 긴 줄을 창 가장자리에서 자동 줄 바꿈*도 있습니다. 기본값은 꺼져 있어 긴 마디도 텍스트의 한 줄에 그대로 남습니다. 대신 패널 너비에 맞춰 텍스트를 줄 바꿈하려면 체크하세요.

## 업데이트

시작하고 약 4초 뒤, Euterpes는 `https://dutrairs.github.io/Euterpes/version.json`에 HTTPS 요청을 한 번 보냅니다. 사용자 에이전트에 프로그램 버전을 담을 뿐 다른 것은 보내지 않습니다. 새 버전이 있으면 작은 알림이 새로운 점을 한 문장으로 알려 주고 **다운로드**를 제안하며, 알림은 버전마다 한 번만 나타납니다. **다운로드**는 snap이면 Snap Store를, `.deb`로 설치했으면 최신 `.deb`를, Windows에서는 Microsoft Store를, 그 밖에는 웹사이트의 다운로드 목록을 엽니다. Windows에서는 Microsoft Store가 새 버전을 제공할 때까지 알림이 나타나지 않으며, 출시 후 며칠이 걸릴 수 있습니다. 실패해도 아무것도 표시되지 않습니다.

확인을 끄려면 *도움말 ▸ 시작할 때 업데이트 확인* 또는 옵션의 *시작할 때 업데이트 확인*의 체크를 해제하세요.

## 제거

*설정 ▸ 앱* 또는 설치 폴더의 제거 프로그램을 사용하세요. 제거 프로그램은 체크되지 않은 상자 **Delete the library, the settings, the logs and the caches**(라이브러리, 설정, 로그, 캐시 삭제)를 보여 줍니다(이 상자의 문구는 영어로만 나옵니다). 그대로 *OK*를 누르면 프로그램만 제거되므로, 다시 설치해도 아무것도 잃지 않습니다. 무엇이 어디에 있는지는 [개인정보](privacy.md#where-your-data-lives)를 참고하세요.

## 소스에서 실행

개발자는 Python 3.12 환경에서 Euterpes를 실행할 수 있습니다. [개발](development.md)을 참고하세요.
