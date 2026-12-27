# 명령줄

`euterpes-cli`는 창에서 하는 작업을 창 없이 실행합니다. `Euterpes.exe` 옆에 설치되며(`pip install`에서는 `euterpes-cli`로 설치), 스크립트와 일괄 작업용입니다. 예를 들어 악보 폴더 검사, 여러 MusicXML 파일 변환, 라이브러리 오디오 렌더링에 쓸 수 있습니다.

```
euterpes-cli check piece.ly                      # 문제를 보고, 문제가 있으면 종료 코드 1
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MEI, ABC, MIDI, LaTeX, 스캔, 녹음
euterpes-cli convert take.mp3 -o take.musicxml   # LilyPond를 거쳐 다른 형식으로 변환
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # 소리(.wav, .flac, .mp3, .ogg); --soundfont your.sf2로 직접 지정
euterpes-cli --json check *.ly                   # 스크립트용 JSON 응답
euterpes-cli info piece.ly                       # 제목, 박자, 조성, 템포, 길이, 각 보표
euterpes-cli transpose piece.ly --to Bb -o b.ly  # 조성으로, 또는 --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # 한 보표만 별도 악보로; --staff 없으면 목록
euterpes-cli library list                        # 폴더별 라이브러리
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## 명령

- **check**는 각 악보를 읽고 이해하지 못한 내용을 줄과 열과 함께 나열합니다. `--left-out`을 쓰면 텍스트에는 남지만 악보에서 표시하거나 재생하지 않는 설정과 명령도 나열하되, 검사를 실패시키는 오류로 보지는 않습니다. 읽을 수 있지만 그리지 않는 항목은 문제가 아닙니다. 알 수 없는 명령은 경고입니다. 단, 파일이 그 명령을 정의할 수 있는 다른 파일을 `\include`하면 경고하지 않습니다. Euterpes 고유의 [무음 명령](score-text.md#silent-commands)을 그것을 정의하는 블록이 없는 파일에서 호출하면 경고입니다. LilyPond가 그 파일을 실행할 수 없기 때문입니다.
- **convert**는 다른 형식의 파일을 가져와 LilyPond 텍스트를 `-o` 또는 표준 출력에 씁니다. `-o`가 다른 형식(`.musicxml`, `.mid`, `.pdf`, `.mp3`, `export`가 쓰는 모든 형식)을 가리키면 음악을 그 형식으로 이어서 변환합니다. `--piece N`은 여러 조각을 담은 LaTeX 파일의 한 조각, ABC 곡집의 한 곡, MEI 파일의 한 곡, 또는 여러 파트를 이어서 인쇄한 PDF의 한 파트를 선택합니다. 스캔(PDF, PNG, JPG, TIFF, SVG)은 Euterpes에 함께 들어 있는 [homr](https://github.com/liebharc/homr)가 읽으며, 녹음(WAV, MP3, FLAC, Ogg)은 단성부로 기보합니다. Euterpes가 내보낸 파일은 악보를 정확히 복원합니다([모든 파일 속 악보 사본](import-export.md#모든-파일-속-악보-사본)). 스캔의 경우 페이지와 비교해 볼 마디(`--json`에서는 `doubtful_bars`), 음악을 읽지 못한 페이지(`unread_pages`), 글자나 기호를 읽는 부분이 실패해 빠진 채 읽힌 페이지와 빠진 내용(`left_out`: 페이지와 빠진 것)을 `-o`의 형식과 관계없이 알려 줍니다. `-o`가 LilyPond가 아닌 형식이면 그 형식이 담지 못하는 내용(`loses`)도 알려 줍니다.
- **export**는 `-o`의 확장자에 따라 그림(`.pdf`, `.png`, `.jpg`, `.svg`), MIDI, 오디오(`.wav`, `.flac`, `.mp3`, `.ogg`), MusicXML(`.musicxml` 또는 `.xml`), 또는 텍스트 사본을 씁니다. `--no-copy`를 쓰지 않으면 악보 사본도 함께 담으며, 이 형식에 담을 수 없는 내용은 표준 오류에 알립니다(`--json`에서는 `"loses"`). PDF에는 `\book`의 모든 악보가 차례로 담기며, 용지와 여백은 파일의 `\paper`가 정한 것을 따릅니다. 다른 형식은 첫 번째 악보를 씁니다. 그림은 내장 조판기가 그립니다. `--engraver lilypond`를 쓰면 `.pdf`, `.png`, `.svg`를 [LilyPond](lilypond.md)로 대신 조판하며, PATH에 없으면 `--lilypond PATH`를 지정합니다. 여러 페이지 그림은 `name-1`, `name-2`처럼 씁니다.
- **render**는 연주를 16비트 WAV로 씁니다. `-o`가 `.flac`로 끝나면 같은 샘플을 약 절반 크기의 FLAC로, `.mp3`로 끝나면 44.1 kHz 모노 192 kbit/s MP3로, `.ogg`로 끝나면 Ogg Vorbis로 씁니다. MP3에는 `lameenc` 인코더가, Ogg에는 `soundfile` 패키지가 필요하며 둘 다 프로그램에 포함되어 있습니다. 하나라도 없으면 알리고 1로 종료합니다. `--soundfont FILE.sf2`로 직접 고른 [사운드폰트](soundfonts.md)를 사용하며(`--preset BANK:PROGRAM`, 기본값은 첫 프리셋), 사용할 수 없는 파일이면 알리고 1로 종료합니다.
- **info**는 악보의 제목과 작곡가, 마디 수, 박자표, 조성, 템포 표시, 초 단위 길이, 텍스트의 문제 수, 각 보표의 이름과 최저·최고음, 악기 이름이 붙은 경우 그 악기 음역을 벗어난 음표 수를 알려 줍니다.
- **transpose**는 `--to` 조성(`D`, `Bb`, `F#m`, `c minor`) 또는 `--interval` 음정으로 악보를 조옮김합니다. 음정은 `"up M3"`, `"down P5"`, `+m2`, `--interval=-A4`처럼 음정 종류와 숫자, 위 또는 아래로 지정합니다(P 완전, M 장, m 단, A 증, d 감). 조표도 옮기며 나머지 텍스트는 그대로 유지합니다.
- **part**는 악보의 보표 목록을 보이거나, `--staff`에 보표 번호나 이름을 주면 그 보표만 별도 악보로 씁니다. 다른 보표는 텍스트에서 제거하되 슬러, 가사, 헤더는 유지하므로 악기 탭의 *파트 추출*과 같습니다.
- **library**는 [라이브러리](library.md)를 다룹니다. `--root FOLDER`가 없으면 프로그램의 라이브러리입니다. `list`는 폴더 아래 모든 곡을, `add FILE`은 `.ly`나 `convert`가 읽는 파일을 PDF, MIDI, 오디오와 함께 추가하며, `--folder`로 위치(`romantic/chopin`, kebab-case), `--title`과 `--composer`로 파일 정보 덮어쓰기를 지정합니다. `move PIECE-OR-FOLDER INTO`는 슬러그로 곡이나 폴더를 옮깁니다(`/`는 최상위). `render-audio`는 모든 곡의 오디오를 다시 렌더링합니다.

`--version`은 버전을 출력하고 종료합니다. `--json`은 명령 앞에 둡니다. 파일을 쓰는 명령은 `{"ok": true, "written": "piece.pdf"}` 같은 객체로 응답합니다. `info`, `--staff` 없는 `part`, `library list`는 찾은 내용으로 응답하고, `check`는 각 파일의 문제를 반환합니다. 실패하면 `{"ok": false, "error": "..."}`입니다.

## 종료 코드

| 코드 | 의미 |
|---|---|
| 0 | 모든 작업이 완료되었습니다. |
| 1 | 악보에 문제가 있거나, 파일이 없거나, 파일을 만들지 못했습니다. |
| 2 | 인수가 잘못되었습니다. |

어디에도 전송하지 않습니다. 명령줄은 지정한 파일만 읽고 씁니다.
