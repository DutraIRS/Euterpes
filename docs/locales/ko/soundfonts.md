# 나만의 soundfont

Euterpes는 작은 내장 합성기로 재생하며 다른 것이 필요하지 않습니다. 더 자연스러운 소리를 원하면 Options에서 무료 soundfont 3종 중 하나를 다운로드하거나 가진 SoundFont 2(`.sf2`) 파일을 가져올 수 있습니다. 프로그램은 아무것도 번들로 넣지 않으며 요청할 때만 다운로드합니다.

## 설치 프로그램에서

Windows 설치 프로그램의 Sound 페이지에서 무료 General MIDI soundfont 3종 또는 없음 중 하나를 고를 수 있습니다.

| 선택 | Soundfont | 크기 | 라이선스 |
|---|---|---|---|
| 없음 | 내장 합성기 | 다운로드 없음 | |
| Light | TimGM6mb | 약 6 MB | GPL 2 |
| Standard (권장) | GeneralUser GS 2.0.3 | 약 32 MB | GeneralUser GS licence |
| Best | MuseScore General | 약 216 MB | MIT |

설치 중 고정 버전을 가리키는 주소에서 진행률 표시와 함께 파일을 다운로드하고 해당 버전의 SHA-256 체크섬으로 검사하여 일치하지 않으면 거부합니다. Euterpes 로컬 데이터의 `Soundfonts` 폴더에 저장되고, 음악과 튜너 음(그랜드 피아노)에 선택되며 Options의 Installed soundfonts에 표시됩니다. 다운로드 실패나 취소 시 내장 합성기로 설치됩니다.

자동 설치는 요청하지 않으면 다운로드하지 않습니다. `/SOUNDFONT=light`, `standard` 또는 `best`로 지정합니다.

## Options에서 다운로드

Options의 Sound를 엽니다. *Free soundfonts to download* 아래 위 표와 같은 세 옵션이 각각 크기와 라이선스와 함께 있습니다.

그 아래 *재미로*에는 설치 프로그램이 제공하지 않는 장난스러운 사운드폰트가 있습니다.

| 사운드폰트 | 크기 | 라이선스 | 설명 |
|---|---|---|---|
| Chiptune: THV bChipFreak | 약 1 MB | CC BY 4.0, Jayvee Enaguas | 8비트 스타일, 모든 General MIDI 악기를 사각파·톱니파·노이즈로 (개발 중) |
| Toy keyboard: Hi-Fi Toy Keyboard | 약 9 MB | CC0 | 장난감 하프, 아코디언, 플루트, 첼레스타 등 |
| Cartoon: LibreAnimals | 약 1 MB | CC0 | 만화 게임 소리 몇 가지: 피아노, 마림바, 수중 하프, 합창 |

모든 곡에 맞지는 않습니다(만화 사운드폰트는 악기가 넷뿐이고, 다른 것들은 일부 General MIDI 악기가 없어 피아노로 연주됩니다).

- **Download**는 설치 프로그램과 같은 고정 주소에서 진행률과 **Cancel**을 표시하며 다운로드하고, SHA-256 체크섬이 맞을 때만 보관합니다. 곧바로 음악(그랜드 피아노)에 사용하며 버튼은 *In use*가 됩니다.
- **Use**는 다시 다운로드하지 않고 이전에 받은 파일로 전환합니다. 전환해도 다른 파일은 삭제하지 않습니다.
- **Delete**는 확인 후 컴퓨터에서 지웁니다. 사용 중이었다면 내장 합성기로 전환합니다.

다운로드 파일은 Euterpes 로컬 데이터의 `Soundfonts` 폴더에 추가한 사본과 함께 저장되고 Installed soundfonts에도 표시됩니다. **Open the soundfonts folder**로 파일을 확인하거나 직접 다른 파일을 넣을 수 있습니다.

## 추가

어디서 구했든 SoundFont 2 파일을 사용할 수 있습니다.

Options의 Sound를 엽니다.

1. Add a soundfont를 누르고 `.sf2` 파일을 고릅니다. Euterpes 로컬 데이터의 `Soundfonts` 폴더로 파일을 복사하려면 먼저 "Keep a copy in this program's own folder"를 선택합니다. 아니면 원래 위치에서 읽습니다.
2. 파일의 프리셋(이름, 뱅크, 프로그램)이 나열됩니다. 첫 프리셋이 바로 음악에 사용됩니다.
3. 목록에서 "Sound of the music"과 "Sound of the tuner's tone"을 고릅니다. 프리셋을 고르지 않으면 튜너는 일반 튜닝음을 냅니다. 반복 샘플은 원하는 만큼 지속하고 원샷 샘플(드럼 등)은 한 번만 울립니다.
4. "Your soundfonts"에 각 파일이 **Use** 또는 **In use**(사용 중인 파일은 굵게)와 **Delete**로 표시됩니다. Delete는 Euterpes가 만든 사본을 확인 후 지우며, 원래 위치에서 읽는 파일은 목록에서만 제거합니다. 원본 파일은 절대 삭제하지 않습니다. 같은 목록의 "Built-in synthesizer"는 soundfont 사용을 중지하고 파일은 유지합니다.

변경은 재시작이나 소리 재시작 없이 즉시 적용됩니다. 손상, SoundFont 2 아님, 이동, 삭제로 파일을 읽지 못하면 Options가 이유를 표시하고 내장 합성기가 재생합니다.

## 지원 내용

프리셋과 악기, 키·벨로시티 범위, 루트 키와 튜닝, 반복, 볼륨 엔벨로프(지연, 어택, 홀드, 디케이, 서스테인, 릴리스), 감쇠를 지원합니다. 필터, 모듈레이터, 효과, 팬, SoundFont 3(압축) 파일은 지원하지 않습니다. 샘플은 처음 재생할 때 파일에서 읽으므로 큰 파일도 메모리를 적게 씁니다.

## 내보내기

WAV/MP3 내보내기, 라이브러리에서 곡의 첫 오디오 생성, 명령줄의 `render --soundfont`는 모두 음악용으로 선택한 프리셋을 사용합니다(명령줄은 지정한 파일만 사용). 메트로놈 클릭은 항상 내장 소리입니다.

## 개인정보

어디에도 전송하지 않습니다. 파일 경로는 이 컴퓨터의 환경설정에 저장됩니다. 설치 프로그램이나 Options에서 직접 선택한 다운로드만 게시 위치에서 파일을 가져옵니다(Light와 Standard는 GitHub, Best는 OSU Open Source Lab의 MuseScore 미러).
