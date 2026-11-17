# 개발

## 설정

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(Linux 및 macOS에서는 `.venv/bin/pip`을 사용합니다.)

Python 3.12 이상이 필요합니다. 모든 항목은 `.venv` 안에 설치하며 시스템 Python에는 설치하지 않습니다.

## 실행

```
.venv\Scripts\python -m euterpes
```

## 검사

커밋 전에 다음 항목을 모두 실행하세요. CI에서도 동일한 항목을 실행합니다.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: 단위, 속성(Hypothesis), 골든, 아키텍처 및 계약 테스트. 분기 커버리지 기준은 전체 85%, `core` 90%입니다.
- ruff: 독스트링 규칙과 함수별 복잡도 상한 10을 적용하는 린트.
- mypy: `euterpes/core`와 `euterpes/services`에 대한 엄격 검사.

`lilypond` 마크가 붙은 테스트는 LilyPond가 설치된 환경에서만 실행됩니다. `hardware` 테스트는 실제 장치가 필요하며 `-m hardware`로 선택한 경우에만 실행됩니다.

문서 원본은 `docs/`에 있으며 정적 Rational Web 사이트는 해당 Markdown 페이지에서 생성됩니다. `.venv\Scripts\python -m tools.build_site`로 다시 생성하세요. 문서 또는 사이트를 변경할 때는 결과물인 `website/` 트리도 함께 커밋하세요. 생성된 HTML을 직접 편집하지 마세요. Pages 워크플로는 `website/`를 다시 빌드한 뒤 배포합니다. 기여 내용은 코드와 테스트로 확인된 기능만 설명해야 합니다. 프로젝트 계획은 기능 목록이 아닙니다.
## 구성

[architecture.md](architecture.md)를 참고하세요. 새 기여자가 기억해야 할 핵심 규칙은 `core/`가 표준 라이브러리만 사용하고, 각 계층은 `tests/test_architecture.py`에서 허용한 항목만 import할 수 있다는 것입니다.

## 모듈 살펴보기

기능 추가는 보통 다음 순서로 진행됩니다.

1. `core/` — 도메인 로직과 단위 및 속성 테스트.
2. `services/` — 로직을 조합하는 유스케이스와 테스트용 가짜 구현.
3. `adapters/` — 실제 하드웨어 또는 외부 프로그램과 가짜 구현에 대한 계약 테스트.
4. `ui/` — 오프스크린으로 테스트하는 위젯.
5. `docs/` 및 `CHANGELOG.md`.

## Windows 패키지 빌드

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

PyInstaller 폴더, 포터블 zip, Inno Setup 설치 프로그램, MSIX 패키지를 생성하며, 각 항목은 패키징된 프로그램의 `--self-test`로 확인합니다.
