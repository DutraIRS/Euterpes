# 연습

**Practice**(**Ctrl+2**)를 엽니다. 나머지 음악을 재생하는 동안 내 파트를 연주하면 결과를 알려 줍니다.

![Practice 페이지](../website/assets/screenshots/practice-light.png)

## 배치

한 번의 연습 설정은 리본의 **Practice** 탭(이 페이지에서만 View 옆에 표시)에 있으며 **Your part**, **The music**, **You play on**, **On the score**로 나뉩니다. 왼쪽 패널은 Write 페이지의 텍스트 위치에 **Loop**, **Start practicing**, **How it went**, **What to practice next**를 담습니다. 경계선의 탭으로 접고 펼치며 드래그로 너비를 바꿀 수 있고 둘 다 기억됩니다.

## 연습 시작

1. **Your part.** 연주할 오선 *Right hand*, *Left hand* 또는 번호와 음자리표의 오선을 고릅니다. 한 번에 한 성부입니다.
2. **The music.** 동작 방식을 고릅니다.
   - **Wait for me**는 연주할 때까지 각 음에서 멈춥니다.
   - **Keep tempo**는 하단 바 템포대로 진행하며 각 음을 *right*, *early*, *late*, *wrong*, *missed*로 판정합니다.
3. **You play on.** *On-screen and computer keys*, MIDI 키보드(*MIDI: 이름*; **Look for MIDI keyboards again**으로 새로 고침), *Microphone (one voice)* 중 하나를 고릅니다.
4. **Start practicing** 또는 하단 바의 Play(**Ctrl+Space**)를 누릅니다. Practice 페이지에서는 연습이 시작됩니다. Stop(**Ctrl+.**)은 연습과 메트로놈을 끝냅니다. Stop 옆 **Restart**(**Ctrl+R**)는 시작이나 반복 시작에서 표시를 지우고 다시 시작하며 미완료 연습은 기록에 포함되지 않습니다.

첫 음으로 커서가 이동해야 합니다. Keep tempo에서는 연주하며 악보에 각 음이 표시되고 중지 시 기대한 음 중 찾은 수와 제시간 비율을 요약합니다.

**You play on** 그룹에는 다음도 있습니다.

- **Hear my part too**: 나머지 음악과 함께 내 파트 재생
- **Sound the notes I play**: 연주한 음 소리(기본 사용)
- **Any octave counts**: 아무 옥타브의 올바른 음 인정. 마이크나 한 옥타브 다른 목소리에 유용

### 화면 건반

*On-screen and computer keys*에서는 피아노가 나타납니다. 클릭하거나 컴퓨터 키 **A W S E D F T G Y H U J**로 C부터 한 옥타브를, **K O L P ; '**로 이어서 연주하고 **Z/X**로 옥타브를 이동합니다. [키보드 단축키](keyboard-shortcuts.md#화면-건반)를 참고하세요.

### 마이크

마이크는 한 번에 한 성부를 따라갑니다. 연습(또는 튜너)이 듣는 동안만 열고 소리는 저장하지 않습니다. 하단 바의 마이크 버튼은 프로그램 전체를 음소거합니다. [개인정보](privacy.md)를 참고하세요.

## 입력 지연

연주한 음은 수 밀리초 늦게 프로그램에 도착하며 입력마다 다릅니다.

1. 입력 목록 옆 메트로놈 버튼을 누릅니다.
2. 클릭에 맞춰 아무 음이나 키를 탭합니다.
3. 클릭과 탭 거리의 중앙값을 측정해 입력 지연으로 설정합니다.

"Input delay: n ms. It is set for practicing."가 표시되어야 합니다. *Options ▸ Input delay when practicing*(0~400 ms)에서 직접 설정할 수도 있습니다. 제시간 음이 늦음으로 판정되면 늘립니다.

## 반복

어려운 마디를 반복합니다.

**가장 빠른 방법:** 음을 선택(하나 클릭 후 Shift+다른 음)하고 하단 바의 **Loop**를 누르면 해당 음이 든 마디가 반복됩니다.

**다른 방법:** **Alt**를 누른 채 악보 마디를 클릭/드래그하거나 왼쪽 패널의 *From bar*와 *to*를 정하고 **Loop** 또는 *Repeat bars*를 선택합니다. 음을 선택하지 않으면 이렇게 고른 마디를 반복하며 한 번도 고르지 않았으면 1~4마디입니다.

반복 마디는 악보에서 음영 처리되고 끝에 도달하면 일반 재생에서도 시작으로 돌아갑니다.

*Start slower, then speed up*을 켜고 표기 템포 대비 *Begin at* 퍼센트, 매회 빨라지는 *Faster by* 단계를 최대 100퍼센트까지 정합니다. 반복을 끄면 Tempo 상자가 다시 적용됩니다.

**Wait for me**에서는 매회 반복 음에서 기다립니다. **Keep tempo**는 각 회차를 별도로 판정하고 진행 회차를 표시합니다. 반복 안의 음만 점수에 포함됩니다.

## 연주 중 악보 표시

**On the score**의 세 스위치는 각각 독립적으로 기억됩니다.

- **Show what I played, as a shadow**: 연주한 음마다 음높이와 시점에 파란 고리를, 건반을 누른 시간만큼 얇은 파란 막대를 표시합니다. 맞은 음은 원래 머리 주위에 고리가 생겨 둘 다 보이며, 빠르고 늦고 틀린 음은 떨어져 표시됩니다. 카운트인 중 건반은 그림자를 남기지 않습니다.
- **Make the current note pulse**: 커서의 음이 한 번 부풀었다 줄어듭니다. Wait for me에서는 기다리는 화음이 연주할 때까지 숨 쉽니다.
- **Show note lengths as bars**: 각 음 뒤에 피아노 롤처럼 음 길이만큼 막대를 그리고 연주 결과에 색을 칠합니다.

## 리듬 게임처럼

리듬 게임 느낌이라면 리본 View 탭에서 **Follow**(*View ▸ Follow the cursor on one line*)를 선택합니다. 곡이 화면 중앙을 가로지르는 끝없는 한 줄이 되고 음자리표·조표·박자표는 왼쪽에 고정되며 마디가 정지한 커서로 이동합니다. **Bouncing dot** 커서(*Options ▸ Practice ▸ Cursor style*)는 음 때마다 공이 착지합니다. 커서 스타일은 선택 즉시 재생과 연습에 적용됩니다.

*Options ▸ Practice*는 **effects**도 고릅니다. **Throb the note head**는 위 pulse처럼 커서 음이 부풉니다. 나머지는 친 음마다 퍼지는 후광, 빛나는 아우라, 날아가는 불꽃, 반짝이는 별, 떠다니는 하트 또는 **fireworks**(솟아올라 호를 그리고 떨어지는 불꽃)를 단독/함께 표시합니다. 후광·아우라는 맞고 제시간이면 초록, 맞았지만 빠르거나 늦으면 호박색입니다. 불꽃, 별, 하트, 불꽃놀이는 여러 색입니다. 틀리거나 놓친 음은 효과를 내지 않고 악보 색으로 결과를 표시합니다.

## 연습 녹화와 다시 보기

*Start practicing* 위 **Record this run**을 켜고 평소처럼 연습합니다. 끝나면 아무것도 연주하지 않은 경우를 제외하고 저장됩니다. Restart하면 미완료 녹음을 버립니다. 녹음은 30분 뒤 멈춥니다.

**Recordings…**는 저장된 연주를 엽니다.

- 왼쪽에서 하나를 고릅니다. **Rename…**으로 이름을 바꾸고 **Delete**로 컴퓨터에서 제거합니다.
- **Play**는 당시 커서, 판정 색, 연주 음 그림자, 선택 효과와 함께 악보를 재현합니다. 슬라이더로 아무 시점으로 이동합니다.
- 악보 아래 목록은 빠름, 늦음, 틀림, 놓침 음과 시간·마디를 모두 표시합니다. 클릭하면 1초 전으로 이동합니다.
- 다른 오선과 메트로놈은 당시대로 들립니다. 마이크는 직접 녹음한 소리, 키보드는 프로그램 소리로 연주한 음을 들립니다.
- **Export audio…**는 믹스를 WAV/MP3로, **Export video…**는 소리와 함께 움직이는 악보를 MP4로 씁니다. 후자는 `PATH`에 [ffmpeg](https://ffmpeg.org/) 설치가 필요하며 Euterpes는 다운로드하지 않고 없으면 회색입니다.

각 녹음은 `Documents\Euterpes\Recordings\<piece>` 폴더에 `take.json`(당시 악보 텍스트, 음, 표시)과 마이크 사용 시 `microphone.wav`를 담습니다.

## 다음에 연습할 내용

완료한 연습마다 틀린 음의 작은 기록이 추가되고 패널은 최대 3개 제안을 만듭니다. 계속 틀리는 손/마디(**Loop these bars** 버튼) 또는 나머지보다 자주 틀리는 종류(6도 이상 도약, 임시표, 점음표·싱코페이션, 빠른 구간, 덧줄 음, 화음, 조표)입니다.

빠름과 늦음은 제외하고 틀림과 놓침만 셉니다. 한 번 실수는 패턴이 아니므로 종류는 최소 8회 시도와 3회 실수, 마디는 두 연습에서 틀려야 합니다. 부족하면 "Keep practicing and suggestions will appear here."가 표시됩니다.

횟수만 보관하며 연주한 음이나 곡 이름은 저장하지 않습니다(음 해시로 곡 구분). 오래된 횟수는 옅어지고 최대 200곡만 기억하며 `%LOCALAPPDATA%\Euterpes`의 `practice-progress.json`에 둡니다. **Forget my history**는 파일을 삭제합니다.
