# Options

**Options**(왼쪽 레일 아래 기어, *Help ▸ Options…* 또는 **Ctrl+,**)에는 Euterpes의 모든 환경설정이 있습니다. 변경은 즉시 적용되고 저장되며 **Close**는 창만 닫습니다. Practice 패널의 스위치나 View 탭의 페이지 모드처럼 다른 곳에도 있는 선택은 같은 설정입니다. 어느 쪽에서 바꾸든 다른 쪽도 따라갑니다.

## General

- 프로그램 **Theme**: Windows 설정 따르기, light, dark, sepia, midnight, black, high contrast. **Black**은 완전한 검정 바탕이며 OLED에서 검은 픽셀을 끄므로 전력을 아끼고 어두운 방에서 더 깊어 보입니다.
- **Accent colour**, **Text colour**, **Link colour**, **Selection colour**: 선택한 테마 위의 사용자 색입니다. 링크 색은 튜토리얼 카드 등의 링크에, 선택 색은 선택 텍스트와 선택 음표에 사용합니다. 지정하지 않으면 링크와 선택에 강조색을 씁니다. 견본을 눌러 즉시 바꾸고 저장하며 테마를 바꿔도 유지됩니다. **Use the theme's colour**는 테마 원래 색으로 돌립니다. 강조색 또는 선택색 위 텍스트는 더 읽기 쉬운 검정이나 흰색입니다.
- 인터페이스 **Language**. 다음 시작 때 적용됩니다.
- **Note names**: **Letters**(C D E F G A B) 또는 **Solfège**(Do Re Mi Fa Sol La Si, Do는 항상 C). 끌어다 놓는 음, Transpose 창의 건반, 튜너, 음역 밖 음표 목록 등의 표시 이름을 즉시 바꿉니다. 악보 텍스트는 LilyPond 음이름을 유지합니다.
- **Library**: 곡을 보관할 위치. **Change…**로 다른 폴더에 옮깁니다([라이브러리](library.md)).
- 편집기의 **Text size**, 긴 줄을 **break at the window's edge**할지 여부.
- **Check for updates at startup**: Euterpes가 네트워크를 쓰는 유일한 시점([개인정보](privacy.md)).
- **Keep a copy of the score inside exported files**: 기본 사용. PDF, 그림, MIDI, MusicXML, 오디오를 다시 열면 손실 없이 복원합니다([가져오기와 내보내기](import-export.md#모든-파일-속-악보-사본)). 받는 사람도 사본을 받습니다.
- **Say what a format cannot hold before exporting to it**: 기본 사용([각 형식이 담는 내용](import-export.md#각-형식이-담는-내용)).

## Score view

- **Theme of the score**: 프로그램 테마와 별개인 악보 종이·잉크 색.
- 세로/가로 또는 **custom**인 **Paper**, **page margins**, 음악 줄 간격, 오선 간격, 제목과 부제 간격, 작곡가 위 간격. 페이지 보기와 PDF 내보내기가 이를 따릅니다.
- **인쇄 악보 크기**는 화면 확대와 상관없이 종이와 PDF에서 음악의 실제 크기를 바꿉니다. 100%는 자동 크기이며, 더 크게 하면 페이지가 더 필요할 수 있습니다. 고른 용지보다 높은 단은 들어가도록 줄어듭니다.
- **페이지 번호, 머리글, 바닥글**: 페이지 번호의 위치(오른쪽 위, 위 또는 아래 가운데, 오른쪽 아래, 또는 없음), 첫 페이지 번호와 그 페이지에 번호를 붙일지, 첫 페이지 다음의 **머리글**과 모든 페이지의 **바닥글**. 머리글과 바닥글에서 `{title}`, `{composer}`, `{page}`는 곡 제목, 작곡가, 페이지 번호가 됩니다.
- **첫 페이지 다음부터 악기 이름 줄여 쓰기**(처음에는 꺼짐): 오선의 `\with` 블록에 따옴표로 쓴 `shortInstrumentName`이나 처음의 `\set Staff.shortInstrumentName`을 페이지 보기와 PDF의 다음 페이지부터 씁니다. 첫 페이지의 모든 단은 전체 `instrumentName`을 유지하고, 짧은 이름이 없는 오선도 전체 이름을 유지합니다.
- 악보를 긴 스크롤, 한 번에 한 페이지, 커서를 지나 이동하는 한 줄 중 하나로 표시.
- **Space the notes by time**으로 커서 속도를 일정하게 유지.
- 읽기 쉽게 음표에 색 입히기: *Colour sharps and flats*는 변형된 모든 음표의 머리, 기호, 줄기, 꼬리, 점, 해당 빔 구간에 샵/플랫 색을 칠합니다. *Colour every note by its name*은 모든 C, D 등에 고유 색을 칠합니다. 화음에서 음표는 화음 전체가 색을 공유하지 않는 한 각 머리에 색을 유지합니다. 견본으로 각 색을 바꿀 수 있습니다.

## Practice

- **Practice mode**: *Wait for me*(올바른 음마다 악보가 기다림) 또는 *Keep tempo*.
- **Play with**: 화면/컴퓨터 키, 마이크, Practice 패널에서 고른 MIDI 키보드.
- **Hear my part played too**, **sound the notes I play**, **accept a right note in any octave**.
- 연주 중 악보 표시: 연주한 음의 **shadows**, 커서의 음 **throbbing**, **how long each note was held**.
- **A loop starts slower, then speeds up**: 느린 시작 지점과 매회 빨라지는 정도. 반복 마디는 곡에 속하며 Practice 패널에서 선택합니다.
- **Timing**: **input delay**와 클릭에 맞춰 움직이는 **pendulum**.
- **The note you hit**: 머리가 **throbs**하거나 **whole note grows and shakes**한 뒤 정상으로 돌아옵니다.
- **Bursts from each note you hit**: 퍼지는 후광, 빛나는 아우라, 날아가는 불꽃, 반짝이는 별, 떠다니는 하트. **Fireworks**는 별도 그룹입니다.
- **Effect colours**: 후광과 아우라는 항상 음의 연주 결과 색을 씁니다. 불꽃, 별, 하트, 불꽃놀이는 선택한 **palette**(무지개, 따뜻한색, 차가운색, 파스텔, 금색 또는 세 가지 **my own three colours**)를 씁니다. 색은 즉시 적용됩니다.
- **The cursor**: 스타일(막대, 점, 튀는 점, 이모지, 튀는 이모지), 이모지와 크기.

## Sound

- **Silence the whole program**, 요청 주체와 관계없이 **keep the microphone closed**. 하단 바 오른쪽 두 버튼도 같습니다.
- 재생 전 **Count-in before playing**, 마디 수. 0이면 바로 시작.
- 튜너 **Pitch of A4**, 400~480 Hz.
- **Picture behind the sound**: 소리가 들릴 때까지 커서, 추, 다른 박자 보기를 기다리는 시간. 사운드 카드는 받은 뒤 잠시 후 소리를 내므로 이를 보정하지 않으면 커서나 추가 들리기 직전에 음을 지나갑니다. **Automatic**은 사운드 카드가 알려 준 지연만큼 기다리며, 늦게 보이면 음악이나 메트로놈 재생 중 최대 500 ms까지 높여 맞춥니다. 음이 울리는 시점이나 Practice 판정에는 영향을 주지 않습니다.
- 음악과 튜너음용 **Soundfonts**([나만의 soundfonts](soundfonts.md)), LilyPond 위치([LilyPond 조판](lilypond.md)).

## 사용하는 곳에 저장

일부 선택은 사용하는 페이지가 기억하므로 Options에 반복하지 않습니다. 창 크기·위치, 최근 파일, 확대율, 악보 옆 텍스트와 너비, 접힌 리본, 반복 마디, Metronome 페이지의 템포와 박, Tuner 페이지의 악기·음·비교, adventure 진행 상황이 이에 해당합니다.
