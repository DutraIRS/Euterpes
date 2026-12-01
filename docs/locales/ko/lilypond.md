# LilyPond 조판

Euterpes는 입력하는 동안 악보를 직접 실시간으로 그립니다. 인쇄할 페이지는 이 형식용 조판기인 [LilyPond](https://lilypond.org)에 악보를 넘길 수도 있습니다. LilyPond는 **선택 사항**입니다. Euterpes는 이를 다운로드하거나 설치하지 않으며, 다른 모든 기능은 없어도 작동합니다.

## 제공되는 기능

LilyPond가 발견되면 **Export** 메뉴에 네 항목이 추가됩니다.

- **Export as PDF with LilyPond**, 같은 방식의 **PNG**, **SVG**.
- **Print preview with LilyPond**: 스크롤 창에 페이지를 표시합니다. 확대·축소하거나 너비에 맞춥니다. 음표 근처를 클릭하면 편집기가 기보된 위치로 이동합니다. LilyPond가 음표와 텍스트를 연결하므로 Euterpes는 클릭에 가장 가까운 연결을 찾습니다. 음표 머리 가까이를 클릭하세요.

조판은 몇 초에서 1분 정도 걸리며 백그라운드에서 실행됩니다. 파일은 선택한 위치에만 씁니다. 여러 페이지 그림은 `name-1.png`, `name-2.png`처럼 씁니다.

LilyPond가 악보를 거부하면 지적한 줄과 함께 메시지를 창에 표시합니다. **Go to line**은 텍스트에서 해당 위치를 선택합니다.

LilyPond가 없으면 이 항목들이 숨겨집니다. 내장 PDF, PNG, SVG 내보내기는 항상 사용할 수 있습니다.

LilyPond가 조판한 파일에도 Euterpes 자체 내보내기처럼 악보 사본이 들어 있으므로 손실 없이 다시 열 수 있습니다. [모든 파일 속 악보 사본](import-export.md#모든-파일-속-악보-사본)을 참고하세요.

## 위치 알리기

Euterpes는 **Options**에서 선택한 위치, `PATH`, 일반적인 Windows 설치 폴더(로컬 앱 데이터 아래 `Program Files\LilyPond*` 및 `Programs\LilyPond*`), 선택한 폴더의 `lilypond.exe` 순으로 찾습니다. Options ▸ LilyPond에는 발견 여부와 위치가 표시되고, 파일이나 폴더 선택, 설치 후 **Find again**이 있습니다. 위치를 직접 골랐는데 그곳에 없으면 다른 프로그램을 조용히 사용하지 않습니다.

명령줄에서는 `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`를 사용합니다.

## 안전

LilyPond는 악보를 프로그램처럼 실행합니다. 파일은 `\include`로 다른 파일을 포함하고 Scheme 코드(`#( ... )`)를 담을 수 있습니다. 따라서 Euterpes는:

- `\include`나 Scheme이 든 악보를 조판하기 전에 확인을 요구합니다. 다운로드한 악보가 예고 없이 코드를 실행할 수 있으므로 직접 만들었거나 신뢰하는 악보에만 허용하세요. 코드는 사용자와 같은 컴퓨터 접근 권한으로 실행됩니다.
- 셸 없이 시간 제한(너무 오래 걸리면 중지), 작업 후 항상 제거되는 임시 폴더에서 LilyPond를 실행하고 악보를 그 폴더의 파일로 전달합니다.

LilyPond에는 더 이상 안전 모드가 없습니다. 2.23.12에서 안전하게 만들 수 없다는 이유로 개발자가 제거했으며, 이후 버전은 안전 모드 요청 시 오류로 중지합니다. Euterpes는 아직 지원하는 구 버전 LilyPond에만 안전 모드(`-dsafe`)를 요청합니다.

어디에도 전송하지 않습니다.

## 제한

- 포인트 앤 클릭은 LilyPond가 SVG 페이지에 쓰는 링크를 사용합니다. `\pointAndClickOff`가 있는 악보에는 링크가 없으므로 미리 보기가 페이지만 표시합니다.
- 미리 보기는 스냅샷입니다. 텍스트를 바꾸면 다시 여세요.
