# 가져오기와 내보내기

## 가져오기

*File ▸ Import…*(**Ctrl+I**) 또는 도구 모음의 **Import**. 결과는 LilyPond 텍스트인 **저장되지 않은 새 악보**로 열립니다. 저장해야 유지됩니다. 열려 있는 악보에 저장되지 않은 변경이 있으면 먼저 묻습니다.

| 가져오는 대상 | 파일 형식 | 설명 |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl`(압축) | 직접 읽습니다. |
| MIDI | `.mid`, `.midi` | 그리드로 양자화해 기보하며 화음, 쉼표, 마디줄을 넘는 붙임줄을 처리합니다. |
| LilyPond | `.ly`, `.ily` | 파일 텍스트를 그대로 사용하며 UTF-8이어야 합니다. |
| LaTeX | `.tex`, `.lytex` | 문서 안의 LilyPond. 여러 곡이 있으면 *Which one?*을 묻습니다. |
| 인쇄 악보 스캔/그림 | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | [Audiveris](https://audiveris.github.io/audiveris/)로 읽습니다. |
| 녹음 | `.wav`, `.mp3`, `.flac`, `.ogg` | 단성부로 기보합니다. [녹음](#녹음실험) 참고. |

Euterpes가 내보낸 파일은 형식과 관계없이 **손실 없이** 열립니다. [모든 파일 속 악보 사본](#모든-파일-속-악보-사본)을 참고하세요.

### 스캔과 Audiveris(실험)

인쇄 악보는 무료 AGPL 프로그램 **Audiveris**로 읽습니다. Euterpes에 포함되어 있으며 그가 읽는 영어 단어 데이터도 있으므로 설치나 업로드가 없습니다. 소스에서 실행할 때 `python tools/fetch_engines.py`가 둘을 받으며, 컴퓨터에 설치된 Audiveris가 있으면 대신 씁니다.

창에서 읽기 진행률을 보여 줍니다. **Continue in the background**는 하단 바로 옮기고 중지할 수 있게 하며, 완료 시 **Open**이 기다립니다. 열려 있는 악보는 묻지 않고 교체되지 않습니다. 여러 페이지를 함께 읽습니다. 한 페이지는 수 초, 오케스트라 악보 몇 페이지는 약 1~2분이 걸립니다.

글자가 텍스트로 있는 PDF에서는 제목, 부제, 작곡가, 작품 번호도 읽습니다. tenuto 표기로 잘못 읽은 점선 *cresc.*나 *dim.* 선도 복원합니다.

인식은 특히 총보에서 완벽하지 않습니다. 각 마디는 박자표에 맞춰 제한하므로 잘못 읽은 음가는 다른 마디가 아니라 그 마디에만 영향을 줍니다. 넘치는 내용은 버리고 빠진 부분은 쉼표로 채웁니다. 페이지와 비교하고 텍스트에서 고친 뒤([음악 쓰기](writing.md)) 재생해 오류를 들어 보세요.

### 녹음(실험)

튜너가 마이크를 듣듯 녹음을 듣고 들은 단성부를 기보합니다. 각 음의 음높이, 시작, 길이뿐 아니라 음이 떨어지는 위치에서 템포, 음에서 조성을 찾습니다. 길고 큰 음이 3박마다 오면 3/4, 아니면 4/4이며 첫 음부터 셉니다(못갖춘마디로 시작하면 마디를 이동해야 함). 다시 친 음은 어택으로 지속음과 구분합니다. 한 번에 악기나 가수 하나일 때 가장 정확하며 화음이나 여러 악기는 한 줄로 나옵니다. 이 컴퓨터의 백그라운드에서 처리합니다. MP3, FLAC, Ogg는 프로그램에 포함된 miniaudio(MIT)로 디코드합니다.

### 기보로 녹음

직접 연주해 입력할 수도 있습니다. [기보로 녹음](recording.md)을 참고하세요.

## 내보내기

도구 모음의 **Export** 또는 *File ▸ Export*를 엽니다. 선택한 위치에만 파일을 씁니다.

| 메뉴 | 결과 |
|---|---|
| Export as PDF | Options에서 고른 종이에 Euterpes 내장 조판기로 그린 악보 |
| Export as a PNG picture | 같은 내용을 그림으로 |
| Export as a JPEG picture | 같은 내용을 JPEG 그림으로 |
| Export as an SVG picture | 같은 내용을 확대 가능한 그림으로 |
| Export as MIDI | 템포 표시와 박자표를 포함한 Standard MIDI File. 다른 프로그램이나 Euterpes가 다시 가져올 때 박자와 기보 길이를 찾습니다. |
| Export as WAV | 16비트 오디오 연주 |
| Export as MP3 | 모노 192 kbit/s, 44.1 kHz MP3 연주 |
| Export as MusicXML | 다른 기보 프로그램용 악보 |
| Save a copy as LilyPond | 텍스트 그대로 |

LilyPond가 설치되면 *Export as PDF/PNG/SVG with LilyPond*와 인쇄 미리 보기도 있습니다. [LilyPond 조판](lilypond.md)을 참고하세요.

### 오디오

WAV와 MP3는 내장 합성기 또는 선택한 [soundfont](soundfonts.md)로 진행률과 함께 백그라운드에서 렌더링합니다. MP3는 프로그램에 포함된 `lameenc`를 통한 LAME로 인코드합니다(LGPL, `THIRD_PARTY_NOTICES.md` 수록). 없으면 메뉴에 이유를 표시합니다.

### MusicXML

음표, 붙임줄, 화음, 잇단음표, 장식음, 성부, 피아노 오선, 조성, 음자리표, 박자, 템포, 셈여림, 헤어핀, 아티큘레이션, 슬러, 가사, 음 위 단어, 서스테인 페달, 마디줄, volta 괄호 반복, 오선 이름과 모든 헤더 필드를 내보냅니다. 음악 아래 문장(`\markup` 단락)과 그림은 MusicXML에 담을 수 없습니다. Euterpes로 다시 읽으면 음표와 표시를 그대로 복원합니다. 공간 쉼표(`s`, 피아니스트가 음표 사이에 쓰는 것)의 셈여림이나 헤어핀은 공간 쉼표에, 장식음은 원래 방식으로 돌아옵니다. 반복은 `\repeat volta`와 `\alternative` 결말로 복원되고 그대로 재생됩니다. 다른 프로그램의 음 시작 위치가 아닌 표시는 공간 쉼표에 둡니다.

MIDI는 음표, 템포, 박자, 조성, 제목, 각 오선의 악기와 소리(`midiInstrument`), 가사를 담지만 슬러, 음자리표, 잇단음표, 장식음, 음 철자는 담지 않습니다.

### 각 형식이 담는 내용

악보 전체를 담을 수 없는 형식으로 쓰기 전에 Euterpes는 이번 악보에서 잃을 내용을 나열합니다. MusicXML에서는 음악 아래 문구, MIDI에서는 슬러와 음자리표, 녹음에서는 기보 전체입니다. 계속하려면 **Export**, 중지하려면 **Cancel**을 누릅니다. *Do not tell me again*을 선택하면 목록을 끄며 *Options ▸ General ▸ Say what a format cannot hold before exporting to it*로 되돌릴 수 있습니다.

### 모든 파일 속 악보 사본

Euterpes가 내보낸 각 파일에는 형식이 사유 데이터를 지원하는 곳에 LilyPond 악보 텍스트 사본이 함께 들어가고 다른 프로그램은 무시합니다. PDF의 `score.ly` 첨부(PDF reader에서 저장 가능), PNG의 텍스트 청크, JPEG/MusicXML/SVG의 주석, MIDI의 추가 트랙, WAV의 청크, MP3의 태그입니다. 이런 파일을 가져오면 주석까지 정확히 복원하며, 형식 간 변환 사슬(MIDI 내보내기, 열기, MP3 내보내기, 다시 열기)도 유지됩니다.

사본에는 파일 나머지의 지문이 있습니다. 다른 프로그램이 파일을 바꾸면 사본이 일치하지 않아 Euterpes가 일반 방식으로 읽으므로 다른 곳의 편집을 덮어쓰지 않습니다. 파일을 보내면 사본도 받습니다. *Options ▸ General ▸ Keep a copy of the score inside exported files* 또는 명령줄 `--no-copy`로 끌 수 있습니다.

### 스크립트에서

같은 가져오기와 내보내기를 창 없이도 사용할 수 있습니다. [명령줄](command-line.md)을 참고하세요.
