# 악보 텍스트

악보는 LilyPond `.ly` 텍스트 파일입니다. Euterpes는 이 텍스트를 악보의 유일한 사본으로 삼고, 이를 읽어 그리기, 재생, 오선 위 편집에 쓰는 모델을 만듭니다. 저장하면 보이는 텍스트가 그대로 저장됩니다. 편집 방법은 [음악 쓰기](writing.md)를 참고하세요.

최소한의 악보:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

함께 제공되는 `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly`(*세이킬로스의 비문*. 작곡가 이름 위의 그림, 악보 아래의 글 한 페이지, 그리스 문자와 라틴 문자로 쓴 가사가 있습니다)가 더 큰 예입니다.

## 이해하는 것

Euterpes는 라이브러리의 10곡을 포함해 LilyPond에서 흔히 쓰이는 부분을 읽습니다.

- 상대 음높이와 절대 음높이. LilyPond의 어느 음 이름 언어로 써도 됩니다(`\include "english.ly"`로 고른 것도 포함).
- 화음, 붙임줄, 슬러, 잇단음표(`\scaleDurations` 포함), 꾸밈음, 여러 성부와 보표(`\new Staff`, `\new PianoStaff`, `\parallelMusic`, `\change Staff`).
- 음자리표, 조, 박자, 빠르기 표시, 반복.
- `\include`로 가져오는 악보 옆의 파일. 표시하고 연주하며, 음표는 그 파일에서 고칩니다.
- `\break`, `\pageBreak`, `\noBreak`와 `\autoBreaksOff`(`\autoLineBreaksOff`, `\autoPageBreaksOff`도). 그 뒤로는 파일이 정한 곳에서만 줄과 페이지가 바뀝니다.
- 마크업이 요청하는 크기, 색, 글꼴 모양과, Scheme 없이 파일이 스스로 만든 마크업 명령.
- `\paper`가 정한 용지, 보표 크기, 간격, 페이지 번호, 바닥글과 각 줄의 위치(`line-break-system-details`). 그 `Y-offset`은 LilyPond가 재는 대로, 페이지의 음악 영역 위쪽에서 줄의 잉크 위쪽까지 잽니다(페이지가 그 위에 무엇을 두든 같습니다). `alignment-distances`는 줄의 보표 사이 간격을 정합니다.
- `\score` 앞의 최상위 `\markup`(그 음악 위에 인쇄).
- 셈여림, 아티큘레이션, 페르마타, 트릴, 그 밖의 흔한 장식음과 기호.
- 서스테인 페달(`\sustainOn`, `\sustainOff`), 음표에 쓴 글자(`^"dolce"`, `-\markup`).
- 파일이 기호에 붙인 자체 약칭. 파일이 정의한 대로 읽습니다. `sn = \sustainOn`과 `sf = \sustainOff`가 있으면 `\sf`는 스포르찬도가 아니라 페달을 뗍니다.
- 작곡가 이름 위의 그림: `\header`에 `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }`을 쓰고 PNG를 악보 옆에 두면(16은 보표 줄 간격 단위의 높이), 그림과 이름이 오른쪽 여백에서 서로 가운데 맞춰집니다. 또는 `dedication`으로 제목 위에 둘 수도 있습니다. LilyPond 2.24 이상도 이를 인쇄합니다.
- 악보 아래의 글: 악보 뒤에 오는 최상위 `\markup` 하나하나가 문단이 되며, 문단 사이에 간격이 있습니다. `\justify-string`은 너비를 채우고(Euterpes는 첫 줄을 들여 쓰지만 LilyPond는 그렇지 않습니다), `\wordwrap-string`은 오른쪽을 들쭉날쭉하게 두며, `\fill-line`은 한 줄을 가운데 맞추고, `\center-column { ... }`은 함께 묶인 여러 줄을 가운데 맞춥니다. 각 줄에 `\italic`이나 `\bold`를 따로 쓸 수 있습니다. `\with-url`은 클릭하면 열리는 링크를 만듭니다.
- 머리말: 마크업만 담은 `\bookpart`는 자체 페이지를 차지하고, `\pageBreak`가 다음 페이지를 시작합니다. `\box \column`은 테두리로 둘러싸이고 `\justify-line`은 자신의 `line-width`에 걸쳐 펼쳐집니다.
- `\with { \override VerticalAxisGroup.remove-first = ##t }`로 비어 있는 동안 숨기는 보표(첫 줄에서도).
- 줄 첫머리 마디 번호의 모양(`\context { \Score … }` 안): `\omit BarNumber`, 그리고 `font-size`, `font-series`, `font-shape`, `self-alignment-X`, `padding`을 쓰는 `\override BarNumber`.
- 세는 순서의 다음이 아닌 마디 번호: `\set Score.currentBarNumber = #20`.
- 여러 줄로 된 `\header`의 이름: `composer = \markup \right-column { "Franz Schubert" "(1797-1828)" }`, 또는 `\column`이나 `\center-column`.
- 페이지의 머리글과 바닥글(`oddHeaderMarkup`, `oddFooterMarkup`): `\column` 안의 줄은 그 `baseline-skip`이 정한 만큼 떨어지고, 둘레의 여백은 `\pad-markup`, 줄 앞은 `\hspace`, 그리고 `\if \on-first-page`, `\unless \on-first-page`, `\if \on-last-page`.
- 가사의 모양(`\context { \Lyrics … }` 안): `font-size`, `font-series`, `font-shape`을 쓰는 `\override LyricText`, 그리고 `nonstaff-relatedstaff-spacing.basic-distance`(보표에서 첫 절까지), `nonstaff-unrelatedstaff-spacing.padding`(가사 아래 보표까지의 여백), `nonstaff-nonstaff-spacing.minimum-distance`(절에서 절까지)를 쓰는 `\override VerticalAxisGroup`.
- 셈여림표와 헤어핀이 놓인 줄의 위치(보표 가운데에서): `\once \override DynamicLineSpanner.Y-offset = #-6`, 그리고 음표에서 옮긴 셈여림표: `-\tweak extra-offset #'(1.5 . 0)\f`.
- 빠르기표의 크기와 위치: `\once \override Score.MetronomeMark.font-size`와 `extra-offset`.
- 음자리표에서 조표까지의 거리(악보 전체): `\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`.

슬러, 붙임줄, 아티큘레이션, 페르마타, 트릴, 셈여림은 오선 위에 그려집니다.

Euterpes가 이해하지 못하는 것은 텍스트에 그대로 남고 절대 삭제되지 않으며, 문제로 표시됩니다. 텍스트에 밑줄이 그어지고, 마우스를 올리면 설명이 나오며, 하단 막대에 개수가 표시됩니다. 악보의 나머지는 여전히 표시되고 재생됩니다. 판독기가 보존하지만 그리지 않는 것은 문제가 아닙니다.

## Euterpes 자체의 추가 사항

파일에는 Euterpes만 읽는 데이터(예: 그림의 출처)를 LilyPond에 안전한 두 가지 방법으로 담을 수 있습니다.

- **사용자 정의 `\header` 필드**: 이름에 하이픈을 써도 됩니다(`euterpes-source = "..."`).
  LilyPond는 알 수 없는 헤더 필드를 불평 없이 그대로 둡니다.
- **일반 문자열 인수를 받는 아무 일도 하지 않는 함수**: 파일 맨 위의 블록에서 정의하고
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) 최상위, 음악 안, 또는 음악 둘레에서 호출합니다(`\euterpes-note "from page 12 of the scan"`). 이 파일은 include 없이 어느 LilyPond에서나 컴파일되며, Euterpes는 각 호출과 인수를 바이트 하나까지 그대로 보존합니다.

둘 다 조용히 읽힙니다. 문제로 표시되지 않으며, 이 때문에 잃는 음표도 없습니다.

### 무음 명령

페이지에 필요한 것을 LilyPond로 적을 방법이 없을 때는 Euterpes 자체 명령이 그것을 말합니다. LilyPond는 실행하고 무시하며 Euterpes의 조판기는 따르는, 아무 일도 하지 않는 함수입니다([ADR 12](adr/012-silent-commands.md)). 이를 호출하는 파일은 Euterpes가 `\version` 뒤에 쓰는 블록, 곧 `% euterpes-commands: begin`과 `% euterpes-commands: end` 사이에서 정의합니다. 이 블록이 없으면 LilyPond가 파일을 실행할 수 없으므로 `check`가 경고를 보고합니다.

| 명령 | 뜻 |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | 줄의 첫 마디가 시작하는 곳에 `line-break-system-details`처럼 씁니다. 줄의 각 마디를 끝내는 세로줄이 시작하는 위치를, 보표 줄의 왼쪽 끝(들여쓰기 뒤)에서 보표 줄 간격 단위로, 마디마다 숫자 하나로 적습니다. 각 마디의 음표는 그 너비에 맞춰 배치되고, 줄은 마지막 숫자에서 끝납니다. |
| `\euterpes-places "x1 x2 \| x3 … xn"` | `\euterpes-bars` 옆에 씁니다. 줄의 음표 위치를 마디별로 적고, 마디 사이에는 세로줄 기호를 둡니다. 마디 안에서 어느 보표에서든 무언가가 시작하는 순간마다 숫자 하나: 음표 머리 또는 쉼표의 가운데를 같은 보표 줄 간격 단위로 적습니다. 숫자가 없는 마디나 숫자 수가 순간의 수와 다른 마디(음표가 추가된 마디)는 Euterpes가 배치합니다. |
| `\euterpes-space "n"` | 최상위에서 악보와 마크업 사이에 씁니다. Euterpes의 페이지에서 그 자리에 보표 줄 간격 `n`만큼 여백을 더합니다(음수면 줄입니다). LilyPond의 페이지는 움직이지 않습니다. `\vspace`는 둘 다 움직입니다. |

## 두 조판기

편집하는 오선은 Euterpes 자체의 실시간 조판기가 그립니다. 빠르고, 읽고 편집하기에 충분합니다. 인쇄할 페이지는 LilyPond가 같은 텍스트를 더 잘 조판합니다. [LilyPond 조판](lilypond.md)을 참고하세요.

## 안전

Euterpes의 판독기는 Scheme 코드를 절대 실행하지 않습니다. LilyPond는 조판할 때 이를 실행하므로, 믿을 수 없는 출처의 악보는 직접 읽어 보지 않았다면 조판하지 마세요. [개인정보](privacy.md#safety-of-score-files)를 참고하세요.
