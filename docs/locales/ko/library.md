# 라이브러리

라이브러리는 Calibre가 책을 모으듯 Euterpes가 곡을 한곳에 보관하는 폴더입니다.

![Library 페이지](../website/assets/screenshots/library-light.png)

## 위치 선택

Windows 설치 프로그램의 *Library* 페이지에서 묻습니다. 제안 위치는 *Documents\Euterpes\Library* 또는 이전에 사용한 폴더입니다. 아무 폴더나 고를 수 있습니다. 다시 설치해도 위치는 유지되고 내용은 추가하지 않습니다. 설치 프로그램이 없는 portable zip과 Linux에서는 첫 실행에 **Where should it live?**를 대신 묻습니다. 나중에 Library 페이지의 **Change library location…**으로 바꿀 수 있으며, 아직 없으면 **Choose a library…**가 표시됩니다.

새 라이브러리에는 체험할 곡 10개가 시대별, 다시 작곡가별 폴더(`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`)로 정리되어 있습니다.

- Seikilos, *The Epitaph of Seikilos*, *Antiquity* 아래(Euterpes가 처음 여는 악보, Seikilos 그림 포함)
- Bach, *Polonaise in F major*
- Petzold, *Minuet in G*(처음 8마디; 이전에 Euterpes가 처음 열던 악보)
- Mozart, *Menuet KV 2*
- Beethoven, *Piano Sonata no. 1, I. Allegro*
- Chopin, *Nocturne op. 9 no. 2*
- Debussy, *Clair de lune*
- Rachmaninoff, *Prelude op. 3 no. 2*
- Beethoven, *Symphony no. 5, I. Allegro con brio*와 *Piano Concerto no. 3, I. Allegro con brio*: 각각 12보표와 17보표의 총보로 된 완전한 1악장으로, 이조 악기와 악기별 소리를 사용해 오케스트라에서 배치와 재생을 시험해 볼 수 있습니다. Mutopia Project의 LilyPond 원본으로 조판했으며 Euterpes가 작성된 그대로 엽니다.

구 버전으로 만든 라이브러리에는 새 버전에 포함된 곡을 각각 한 번만 추가하며, 사용자가 삭제한 곡은 다시 추가하지 않습니다.

설정과 오디오 렌더링은 백그라운드에서 진행되며 페이지에 표시됩니다.

## 둘러보기와 열기

**Library**(**Ctrl+5**)를 엽니다. 트리 위의 **Search**는 입력한 모든 단어가 제목, 작곡가, 작품번호, 연도, 성격, 출처, 폴더 중 하나에 있는 곡만 남깁니다. 대소문자와 액센트는 구분하지 않습니다. 트리는 디스크의 라이브러리 폴더 그대로입니다. 폴더는 범주이고 곡은 잎입니다. 디스크에서 폴더는 kebab-case이며 화면에는 Title Case로 표시됩니다(`late-romantic`은 *Late Romantic*). 곡은 제목을 표시하며 클릭하면 작곡가, 작품번호, 연도, 성격, 출처, 라이선스를 봅니다. 곡 폴더에 PDF가 있으면 처음 12페이지를 세부 정보 옆에서 스크롤해 볼 수 있습니다.

## 정리

트리를 오른쪽 클릭하면 **New category…**, **Rename category…**, **Remove category**(빈 폴더만)가 있습니다. 곡에서는 **Rename piece…**로 새 제목을 주고 해당 폴더와 `.ly`, `.pdf`, `.wav`, `.mid` 파일 이름을 바꿉니다. **Remove piece…**는 확인 후 폴더를 휴지통으로 옮기며 복원할 수 있습니다. **Show in folder**는 곡이나 범주의 폴더를 파일 관리자에서 엽니다. 곡이나 범주를 다른 범주로 끌면 그 아래로, 빈 공간으로 끌면 최상위로 옮깁니다. 디스크 폴더도 즉시 같은 방식으로 바뀌므로 라이브러리 폴더와 페이지가 다르지 않습니다. 반대로 파일 관리자에서 폴더를 만들고, 이름 바꾸고, 이동·삭제하거나 곡의 `metadata.json`을 편집해도 페이지는 잠시 후 갱신됩니다. 구 버전 라이브러리의 곡이 시대 폴더 바로 아래 있으면 다음에 열 때 시대/작곡가별로 재배열하며, 다른 곳에 둔 곡은 그대로 둡니다.

**Open to practice**는 곡을 Write 페이지에서 **저장되지 않은 새 악보**로 엽니다. 트리에서 곡을 더블 클릭하면 버튼 없이 바로 엽니다. 사본에서 하는 작업은 라이브러리 자체를 바꾸지 않습니다. 편집을 보관하려면 저장합니다(**Ctrl+S**).

## 곡 추가

Library 페이지의 **Add a piece…** 또는 **Ctrl+Shift+I**(*File ▸ Add to library…*)를 누르고 LilyPond, MusicXML, MIDI, LaTeX, 스캔, 녹음 파일을 고릅니다([가져오기와 내보내기](import-export.md)). LilyPond 파일은 원문 그대로, 지정한 옆 그림과 함께 들어옵니다. 열려 있는 악보는 바뀌지 않습니다. Euterpes가 제목과 작곡가를 추정하므로 확인하고 *Catalogue number*, *Year*, *Character*, *Source*, *Licence*, *Folder*(예: `romantic/chopin`)를 채운 뒤 확정합니다. 이어 PDF, MIDI, 오디오를 만듭니다.

## 디스크 구조

각 곡은 곡 이름의 폴더 하나에 다음을 담습니다.

- LilyPond 원본(`.ly`)
- MIDI 파일
- 조판 PDF
- 오디오(내장 합성기로 렌더링한 WAV)
- `metadata.json`

곡 폴더 위 폴더는 작곡가, 시대 등 원하는 대로 얼마든 깊게 구성할 수 있으며 페이지나 파일 관리자에서 바꿀 수 있습니다. `metadata.json`이 있는 폴더가 곡입니다. 다른 폴더처럼 복사, 백업, 동기화할 수 있습니다.

구 버전으로 만든 오디오가 있는 라이브러리는 백그라운드에서 한 번 다시 렌더링합니다.

Euterpes에 포함된 곡은 퍼블릭 도메인 또는 Creative Commons Attribution-ShareAlike 라이선스이며 각각 세부 정보에 출처와 라이선스를 표시합니다.
