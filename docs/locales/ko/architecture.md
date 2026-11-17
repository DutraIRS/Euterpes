# 아키텍처

Euterpes는 다섯 계층으로 구성되며, import 규칙 위반 시 테스트(`tests/test_architecture.py`)가 빌드를 실패시킵니다.

```text
ui/         Qt 위젯. PySide6 위젯을 import하는 유일한 패키지.
services/   Qt를 사용하지 않는 유스케이스: 열린 문서, 재생, 연습, 가져오기.
adapters/   하드웨어와 외부 프로그램: 사운드 카드, MIDI 포트, LilyPond, OMR 엔진.
dsp/        numpy를 사용하는 신호 처리: 신시사이저 음색, 클릭, 피치 추적.
core/       순수 Python과 표준 라이브러리만 사용하는 도메인: LilyPond 부분집합, 악보 모델,
            타이밍, 기보 레이아웃, 연습 로직, 포트.
```

- `core`는 표준 라이브러리만 import합니다.
- `dsp`는 numpy와 `core`를 import합니다.
- `adapters`는 각자의 서드파티 라이브러리, `core`, `dsp`를 import하며 Qt는 절대 import하지 않습니다.
- `services`는 `core`만 import합니다. 어댑터는 생성자 인수로 전달받습니다.
- `ui`는 무엇이든 import할 수 있습니다. 합성 루트인 `app.py`만 `ui`를 import합니다.

클록, 사운드 카드, MIDI 포트, 신시사이저, 인쇄용 엔그레이버, 인식 엔진 등 모든 외부 의존성은 `core/ports.py`의 작은 `Protocol`로 정의되며 테스트에서는 가짜 구현을 사용합니다. 따라서 하드웨어 없이 전체 프로그램을 테스트하고 `adapters/`와 `ui/`만 다시 작성해 이식할 수 있습니다.

이 구조의 근거는 [결정 기록](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr)에 설명되어 있습니다. 기술 스택(ADR 1), 계층(ADR 2), 텍스트를 단일 진실의 원천으로 삼는 결정(ADR 3), 두 엔그레이버(ADR 4), 단일 클록(ADR 5)을 참고하세요.

## 핵심 모듈

| 모듈 | 역할 |
|---|---|
| `core/pitch.py` | 표기 음높이, 음정, 조표, MIDI 번호 |
| `core/duration.py` | 온음표를 기준으로 한 정확한 분수 형태의 기보 길이 |
| `core/model.py` | 악보 모델: 이벤트, 성부, 보표, 마디, 반복 |
| `core/bars.py` | 기보 시간을 마디로 나누기 |
| `core/timing.py` | 템포 맵, 재생 순서, 마디와 박 |
| `core/playback.py` | 악보를 시간 지정된 발음 노트로 변환 |
| `core/metronome.py` | 클릭 일정, 카운트인, 탭 템포 |
| `core/transport.py` | 재생, 일시 정지, 탐색, 루프, 템포 배율, 홀드 |
| `core/midifile.py` | 최소한의 Standard MIDI File 기록기 |
| `core/lilypond/` | 어휘 분석기, 파서, 인터프리터, 작성기, 편집, 문서 |
| `core/engraving/` | 라이브 엔그레이버 레이아웃 |
| `core/practice/` | 예상 음표, 추적기, 평가, 분할 |
