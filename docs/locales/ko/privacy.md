# 개인정보

## 컴퓨터 밖으로 나가는 것

**작은 업데이트 확인 하나와 직접 요청한 다운로드 외에는 아무것도 없습니다.** 계정, 원격 측정, 광고가 없고 작업 중 인터넷에서 아무것도 불러오지 않습니다. 가능한 모든 네트워크 요청은 다음과 같습니다.

| 시점 | Euterpes의 접속처 | 전송 내용 |
|---|---|---|
| 시작 후 약 4초(끄기 가능) | `https://dutrairs.github.io/Euterpes/version.json` | 해당 파일에 대한 HTTPS 요청 하나와 `User-Agent: Euterpes/<version>` 헤더. 악보, 설정, 식별자는 없습니다. 실패는 표시하지 않습니다. |
| 웹 링크, **Donate**, *Help ▸ Documentation*, 업데이트 알림의 **Download**, **Get Audiveris** 클릭 | 웹 브라우저가 페이지를 엽니다 | Euterpes에서 보내는 것은 없습니다. |
| 오류 창에서 **Report on GitHub…** 선택 | 제목이 채워진 빈 이슈 양식이 브라우저에 열립니다 | 직접 보고서를 붙여 제출할 때까지 전송하지 않습니다. |
| 설치 중 Sound 페이지에서 soundfont 선택 | GitHub 또는 최고 품질용 OSU Open Source Lab의 MuseScore 미러 | 해당 파일의 HTTPS 다운로드 하나. 사용자/컴퓨터 정보는 없습니다. |
| *Options ▸ Sound*의 무료 soundfont 옆 **Download** | 설치 프로그램과 같은 주소 | `User-Agent: Euterpes/<version>` 헤더가 있는 HTTPS 다운로드 하나. SHA-256 체크섬이 맞을 때만 보관하고 사용자/컴퓨터 정보는 없습니다. |

업데이트 확인을 끄려면 *Help ▸ Check for updates at startup*(또는 Options의 같은 항목)를 해제합니다. 그러면 Euterpes 자체가 네트워크 요청을 하지 않습니다.

LilyPond, Audiveris, soundfont는 **이 컴퓨터에서** 실행되거나 읽히며 작업은 업로드되지 않습니다.

## 마이크

마이크는 튜너, 연습, 녹음이 듣는 동안에만 엽니다. 음높이를 찾기 위해 들어오는 소리를 즉시 분석하며 **전송하지 않고** 로그에도 쓰지 않습니다. 한 가지 경우에만 저장됩니다. Practice 페이지에서 **Record this run**을 선택하고 마이크로 연주하면 `Documents\Euterpes\Recordings`에 남아 *Recordings…* 또는 직접 삭제할 때까지 보관됩니다. 기보 녹음은 악보를 저장할 때까지만 연주 음을 메모리에 유지합니다.

하단 바의 두 스위치가 모든 기능보다 우선합니다. **microphone**은 요청이 있어도 마이크를 닫아 두고, **sound**는 프로그램 전체를 음소거합니다. 상태는 기억됩니다.

## 데이터 위치

| 항목 | 위치 |
|---|---|
| 악보 | 저장한 위치 |
| 라이브러리: 각 곡의 LilyPond, MIDI, PDF, 오디오, `metadata.json` | 선택한 폴더, 기본값 *Documents\Euterpes\Library* |
| 환경설정과 adventure 진행 | 레지스트리 `HKEY_CURRENT_USER\Software\Euterpes\Euterpes` |
| 다음에 연습할 내용 | `%LOCALAPPDATA%\Euterpes`의 `practice-progress.json`. 횟수만 있고 음이나 곡 이름은 없습니다. 최대 200곡. **Forget my history**가 삭제합니다. |
| 로그 | `%LOCALAPPDATA%\Euterpes\Logs`, 약 1 MB마다 순환하는 파일 4개. 음악이 아니라 오류를 기록합니다. |
| *Keep a copy*로 추가한 soundfont 사본 | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| 악보 텍스트 사본 | 내보낸 각 파일(PDF, 그림, MIDI, MusicXML, 오디오) 내부. 손실 없이 다시 열 수 있습니다. 받는 사람도 주석 포함 사본을 받으므로 *Options ▸ General*에서 끌 수 있습니다([세부 사항](import-export.md#모든-파일-속-악보-사본)). |

오류 창은 전체 traceback을 표시합니다. **Copy the report**는 홈 폴더를 `~`로 표시해 사용자 이름을 공유하지 않고 클립보드에 복사합니다.

## 악보 파일 안전

`.ly` 파일은 Scheme 코드를 포함할 수 있지만 Euterpes 자체 reader는 실행하지 않습니다. LilyPond는 조판할 때 컴퓨터 접근 권한으로 실행하므로(LilyPond 2.23.12 이후 안전 모드 없음), Euterpes는 `\include`나 Scheme이 든 악보를 조판하기 전 묻고 임시 폴더와 시간 제한을 사용합니다. [LilyPond 조판](lilypond.md#안전)을 참고하세요.

## 전체 삭제

제거 프로그램은 **Also delete your Euterpes library and all of Euterpes' data?**를 묻습니다. 기본값 *No*에서는 프로그램만 제거합니다. *Yes*는 라이브러리 폴더, 설정, 로그, 로컬 데이터도 삭제합니다. 자동 제거(`/VERYSILENT`)는 `/DELETEDATA`를 추가하지 않으면 데이터를 유지합니다. 직접 삭제하려면 라이브러리 폴더, `%LOCALAPPDATA%\Euterpes`, 위 레지스트리 키를 제거하세요.
