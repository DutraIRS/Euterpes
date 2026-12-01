# Командная линия

`euterpes-cli` делает без окна то, что программа делает с одним. Он установлен рядом с `Euterpes.exe` (и как `euterpes-cli` с `pip install`), и предназначен для сценариев и пакетной работы: проверка папки оценок, преобразование кучи файлов MusicXML или рендеринг аудио библиотеки.

```
euterpes-cli check piece.ly                      # problems; exit code 1 if there are any
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MIDI, LaTeX, a scan or a recording
euterpes-cli convert take.mp3 -o take.musicxml   # any format to any other, through LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .mp3 .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # the sound (.wav or .mp3); add --soundfont your.sf2 for your own
euterpes-cli --json check *.ly                   # answers in JSON, for scripts
euterpes-cli info piece.ly                       # titles, metre, key, tempo, length, each staff
euterpes-cli transpose piece.ly --to Bb -o b.ly  # to a key, or --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # one staff as its own score; no --staff lists them
euterpes-cli library list                        # the library, under its folders
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## командование

-**check**читает каждый балл и перечисляет то, что он не мог понять, с строкой и столбцом.
Вещи, которые читатель хранит, но не рисует, не являются проблемами. Команда, которую он не знает, является предупреждением, если только файл `\include` не может определить его.
-**convert**импортирует файл другого рода и пишет текст LilyPond, на `-o` или на стандарт
Когда `-o` называет другой формат (`.musicxml`, `.mid`, `.pdf`, `.mp3`, все, что пишет `export`), музыка переходит к нему. `--piece N` выбирает один фрагмент файла LaTeX, который содержит несколько фрагментов. Сканирование (PDF, PNG, JPG, TIFF, SVG) необходимо [Audiveris](https://audiveris.github.io/audiveris/) установлен; записи (WAV, MP3, FLAC, Ogg) записываются как один голос. Экспортированный файл Euterpes точно возвращает свой партитура (копия внутри него ](import-export.md#a-copy-of-the-score-in-every-file)).
-**export**пишет картинку (`.pdf`, `.png`, `.jpg`, `.svg`), MIDI, аудио, MusicXML
(`.musicxml` или `.xml`) или копия текста суффиксом `-o`. Файл несет копию балла, если не указан `--no-copy`, и то, что формат не может содержать этот балл, отмечается по стандартной ошибке (под `"loses"` с `--json`). Фотографии нарисованы собственным гравером программы; с `--engraver lilypond` установлен `.pdf`, `.png` или `.svg` [LilyPond](lilypond.md) вместо этого (дайте `--lilypond PATH`, когда он не находится на PATH). Фотография нескольких страниц написана как `name-1`, `name-2` и так далее.
-**render**записывает производительность в виде 16-разрядного файла WAV или в виде моно 192 kbit/s MP3 при
44,1 кГц, когда `-o` заканчивается в `.mp3`. MP3 нуждается в кодере `lameenc`, который поставляется с программой; если он отсутствует, команда говорит это и выходит с 1. `--soundfont FILE.sf2` воспроизводит его с вашим собственным [soundfont](soundfonts.md) (`--preset BANK:PROGRAM`, по умолчанию первый); сообщается о непригодном файле и выходит с 1.

-**info**рассказывает, что держит партитура: ее название и композитор, количество баров, время
Подписи, ключ, отметки темпа, длина в секундах, проблемы `check` перечислили бы, и для каждого сотрудника его имя, его самые низкие и самые высокие ноты и, когда он назван в честь инструмента, сколько нот выходит за пределы диапазона этого инструмента.
-**transpose**записывает балл, перенесенный `--to` на ключ (`D`, `Bb`, `F#m`, `c minor`) или
`--interval`: качество и количество, вверх или вниз, как `"up M3"`, `"down P5"`, `+m2` или `--interval=-A4` (P perfect, M major, m minor, A augmented, d diminished). Ключевые подписи также движутся; все остальное в тексте сохраняется в письменном виде.
-**part**перечисляет стойки балла, или, с `--staff` и номер или имя сотрудника,
Он пишет, что нотный стан — это его собственный партитура: текст с другими блоками удаляется, поэтому его оскорбления, тексты и заголовок сохраняются, как это делает вкладка «Извлечение» на вкладке «Инструменты».
-**library**работает на [library](library.md), собственной программе, за исключением `--root FOLDER`
Назовите другое. `list` показывает каждую произведение под своими папками; `add FILE` добавляет файл `.ly` или что-либо, что читает `convert`, с его PDF, MIDI и аудио, `--folder` размещает его (`romantic/chopin`, написанный в кебаб-кейсе) и `--title` и `--composer`, переопределяя то, что говорит файл; `move PIECE-OR-FOLDER INTO` перемещает произведение (по ее слагу) или папку, `/` является вершиной; `render-audio` воспроизводит звук каждой части снова.

`--version` печатает версию и выходы. `--json` идет перед командой. Каждая команда отвечает с таким объектом, как `{"ok": true, "written": "piece.pdf"}` или `{"ok": false, "error": "..."}`; `check` отвечает с проблемами каждого файла.

## Коды выхода

| Код | значение |
|---|---|
| 0 | Все прошло хорошо. |
| 1 | У партитура есть проблемы, файл отсутствует или файл не может быть создан. |
| 2 | Аргументы были ошибочными. |

Ничто никуда не отправляется: командная строка читает и записывает только те файлы, которые вы называете.
