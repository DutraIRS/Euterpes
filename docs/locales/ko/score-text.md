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
- `\break`와 `\pageBreak`.
- 마크업이 요청하는 크기, 색, 글꼴 모양과, Scheme 없이 파일이 스스로 만든 마크업 명령.
- `\paper`가 정한 용지, 보표 크기, 간격, 페이지 번호, 바닥글.
- `\score` 앞의 최상위 `\markup`(그 음악 위에 인쇄).
- 셈여림, 아티큘레이션, 페르마타, 트릴, 그 밖의 흔한 장식음과 기호.
- 서스테인 페달(`\sustainOn`, `\sustainOff`), 음표에 쓴 글자(`^"dolce"`, `-\markup`).
- 파일이 기호에 붙인 자체 약칭. 파일이 정의한 대로 읽습니다. `sn = \sustainOn`과 `sf = \sustainOff`가 있으면 `\sf`는 스포르찬도가 아니라 페달을 뗍니다.
- 작곡가 이름 위의 그림: `\header`에 `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }`을 쓰고 PNG를 악보 옆에 두면(16은 보표 줄 간격 단위의 높이), 그림과 이름이 오른쪽 여백에서 서로 가운데 맞춰집니다. 또는 `dedication`으로 제목 위에 둘 수도 있습니다. LilyPond 2.24 이상도 이를 인쇄합니다.
- 악보 아래의 글: 악보 뒤에 오는 최상위 `\markup` 하나하나가 문단이 되며, 문단 사이에 간격이 있습니다. `\justify-string`은 너비를 채우고(Euterpes는 첫 줄을 들여 쓰지만 LilyPond는 그렇지 않습니다), `\wordwrap-string`은 오른쪽을 들쭉날쭉하게 두며, `\fill-line`은 한 줄을 가운데 맞추고, `\center-column { ... }`은 함께 묶인 여러 줄을 가운데 맞춥니다. 각 줄에 `\italic`이나 `\bold`를 따로 쓸 수 있습니다. `\with-url`은 클릭하면 열리는 링크를 만듭니다.
- `\with { \override VerticalAxisGroup.remove-first = ##t }`로 비어 있는 동안 숨기는 보표(첫 줄에서도).

슬러, 붙임줄, 아티큘레이션, 페르마타, 트릴, 셈여림은 오선 위에 그려집니다.

Euterpes가 이해하지 못하는 것은 텍스트에 그대로 남고 절대 삭제되지 않으며, 문제로 표시됩니다. 텍스트에 밑줄이 그어지고, 마우스를 올리면 설명이 나오며, 하단 막대에 개수가 표시됩니다. 악보의 나머지는 여전히 표시되고 재생됩니다. 판독기가 보존하지만 그리지 않는 것은 문제가 아닙니다.

## Euterpes 자체의 추가 사항

파일에는 Euterpes만 읽는 데이터(예: 그림의 출처)를 LilyPond에 안전한 두 가지 방법으로 담을 수 있습니다.

- **사용자 정의 `\header` 필드**: 이름에 하이픈을 써도 됩니다(`euterpes-source = "..."`).
  LilyPond는 알 수 없는 헤더 필드를 불평 없이 그대로 둡니다.
- **일반 문자열 인수를 받는 아무 일도 하지 않는 함수**: 파일 맨 위의 블록에서 정의하고
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) 최상위, 음악 안, 또는 음악 둘레에서 호출합니다(`\euterpes-note "from page 12 of the scan"`). 이 파일은 include 없이 어느 LilyPond에서나 컴파일되며, Euterpes는 각 호출과 인수를 바이트 하나까지 그대로 보존합니다.

둘 다 조용히 읽힙니다. 문제로 표시되지 않으며, 이 때문에 잃는 음표도 없습니다.

## 두 조판기

편집하는 오선은 Euterpes 자체의 실시간 조판기가 그립니다. 빠르고, 읽고 편집하기에 충분합니다. 인쇄할 페이지는 LilyPond가 같은 텍스트를 더 잘 조판합니다. [LilyPond 조판](lilypond.md)을 참고하세요.

## 안전

Euterpes의 판독기는 Scheme 코드를 절대 실행하지 않습니다. LilyPond는 조판할 때 이를 실행하므로, 믿을 수 없는 출처의 악보는 직접 읽어 보지 않았다면 조판하지 마세요. [개인정보](privacy.md#safety-of-score-files)를 참고하세요.
