# 아키텍처

Euterpes는 다섯 계층으로 구성되며, import 규칙 위반 시 테스트(`tests/test_architecture.py`)가 빌드를 실패시킵니다.

```text
ui/         Qt 위젯. PySide6 위젯을 import하는 유일한 패키지.
services/   Qt를 사용하지 않는 유스케이스: 열린 문서, 재생, 연습, 녹음, 가져오기.
adapters/   하드웨어와 외부 프로그램: 사운드 카드, MIDI 포트, LilyPond, homr, MP3, Ogg.
dsp/        numpy를 사용하는 신호 처리: 신시사이저 음색, 사운드폰트, 클릭, 음높이 추적.
core/       표준 라이브러리만 쓰는 순수 Python 도메인: LilyPond 부분집합,
            악보 모델, 타이밍, 조판 레이아웃, 연습 로직, 포트.
```

- `core`는 표준 라이브러리만 import합니다.
- `dsp`는 numpy와 `core`를 import합니다.
- `adapters`는 각자의 서드파티 라이브러리, `core`, `dsp`를 import하며 Qt는 절대 import하지 않습니다.
- `services`는 `core`만 import합니다. 어댑터는 생성자 인수로 전달받습니다.
- `ui`는 무엇이든 import할 수 있습니다. 합성 루트인 `app.py`, `__main__.py`, 그리고 조판기의 페인터로 화면 밖에서 그림을 그리는 `cli.py`와 `cli_tools.py` 외에는 아무것도 `ui`를 import하지 않습니다.
- Android 앱의 파사드인 `mobile.py`와 그 부품인 `mobile_*.py`는 `core`, `dsp`, `services`, `paths`, `i18n`, 카메라 스캔을 위한 homr와 함께 `omr_worker`, LaTeX 블록을 위한 latex2mathml을 import하며, Qt와 `ui`는 절대 import하지 않습니다.

클록, 사운드 카드, MIDI 포트, 신시사이저, 인쇄용 조판기, 인식 엔진, MP3 인코더 등 모든 외부 의존성은 `core/ports.py`의 작은 `Protocol`로 정의되며 테스트에서는 가짜 구현을 사용합니다. 덕분에 하드웨어 없이 전체 프로그램을 테스트할 수 있습니다.

코드를 이루는 세 가지 규칙이 있습니다.

1. **텍스트가 곧 원본입니다.** 악보는 `.ly` 파일입니다. 오선 위에서 한 편집은 텍스트 편집을 돌려주는 순수 함수입니다(`core/lilypond/note_edits.py`, `editing.py`). 악보 모델을 바꾼 뒤 다시 써 넣는 일은 없습니다.
2. **정확한 시간.** 기보된 위치와 길이는 온음표에 대한 `Fraction`입니다. 가장자리에서만 float 초로 바뀝니다.
3. **하드웨어가 아니라 포트.** 포트는 그것을 처음 쓰는 코드와 함께 추가됩니다.

이 구조의 근거는 [결정 기록](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr)에 있습니다. 기술 스택(ADR 1), 계층(ADR 2), 텍스트를 단일 진실의 원천으로 삼는 결정(ADR 3), 두 조판기(ADR 4), 단일 클록(ADR 5), LilyPond로 유지하는 악보 형식(ADR 6), Chaquopy를 쓰는 Android(ADR 7), 미리 렌더링하는 재생(ADR 8), 읽기와 편집(ADR 9), 악보 텍스트에 덧붙이기(ADR 10), 모든 플랫폼을 위한 하나의 코어(ADR 11)를 참고하세요.

## 핵심 모듈

| 모듈 | 역할 |
|---|---|
| `core/pitch.py`, `duration.py` | 표기 음높이, 조, 음정. 정확한 분수로 나타낸 길이 |
| `core/model.py` | 악보 모델: 이벤트, 성부, 보표, 마디, 반복 |
| `core/lilypond/` | 어휘 분석기, 파서, 인터프리터, 작성기, 텍스트 편집, 문서 |
| `core/bars.py`, `timing.py` | 시간을 마디로 나누기. 템포 맵, 재생 순서 |
| `core/playback.py` | 악보를 시간이 정해진 울리는 음으로 변환 |
| `core/metronome.py`, `transport.py`, `looping.py` | 클릭과 박자 세기. 재생, 탐색, 빠르기. 구간 반복과 빠르기 증가 |
| `core/engraving/`, `engraved.py` | 실시간 조판기의 레이아웃. LilyPond의 조판 결과 |
| `core/practice/` | 예상 음표, 팔로워, 판정, 보정, 약점 통계, 제안 |
| `core/exercises/` | 연습 문제의 음악(프레이즈 계획, 리듬, 선율)과 받아쓰기 채점 |
| `core/editing/` | 데스크톱과 Android가 함께 쓰는 일반 데이터로서의 오선 도구: 활성화된 도구, 선택, 배치, 마디 작업 |
| `core/recording.py`, `transcription.py` | 실시간으로 연주한 음을 악보로 변환. 녹음에서 들리는 하나의 성부를 받아 적기 |
| `core/importers/`, `core/exporters/` | MusicXML, MEI, ABC, MIDI, LaTeX 가져오기와 스캔한 페이지에 필요한 보정. MusicXML 내보내기 |
| `core/carrier.py` | 내보낸 모든 파일 안에 든 악보 사본 |
| `core/latex_page.py` | TeX가 없는 휴대전화를 위해 LaTeX 블록을 MathML 웹 페이지로 |
| `core/instruments.py`, `tuning.py` | 악기 음역. 튜너 계산과 현 |
| `core/library.py` | 라이브러리의 곡 메타데이터 |
| `core/midifile.py` | 최소한의 Standard MIDI File 작성기 |

## 다른 계층

| 계층 | 예 |
|---|---|
| `dsp/` | `synth.py`(내장 음색), `sf2.py`와 `soundfont.py`(SoundFont 2 파일), `switching.py`, `offline.py`(샘플로 렌더링), `flac.py`(FLAC 내보내기, numpy만 사용), `pitch.py`(YIN), `click.py`, `woodblock.py`(리듬 게임의 소리) |
| `adapters/` | `audio.py`(사운드 카드), `midi.py`, `lilypond.py`, `omr.py`(homr, 별도 프로세스의 `omr_worker.py`가 실행. `euterpes/`에서 워커 옆에 있는 `omr_words.py`, `omr_wedges.py`, `omr_pedal.py`가 페이지의 글자, 헤어핀, 페달을 읽음), `mp3.py`(LAME), `ogg.py`(Ogg Vorbis, soundfile 사용), `sound_files.py`(녹음 파일, miniaudio 사용), `updates.py`, `downloads.py`(사운드폰트와 Tectonic, SHA-256으로 확인) |
| `services/` | `session.py`, `player.py`, `render_playback.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py`(연결부. `window_parts.py`가 부품을 만들고, `*_controller.py` 파일에 기능이 있음), 각 페이지, `exercises.py`(연습 문제 탭), `staff_editor.py`(오선 위 제스처를 텍스트 편집으로), `score_view.py`, `theme.py`, `tutorial.py` |

변경 가능한 상태는 몇몇 서비스에만 있으며, `core`의 모델은 고정되어 있습니다(`slots` 데이터클래스).
