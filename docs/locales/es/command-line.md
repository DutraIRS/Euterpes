# Línea de comando

`euterpes-cli` hace sin ventana lo que hace el programa con una. Está instalado al lado
`Euterpes.exe` (y como `euterpes-cli` con `pip install`), y está pensado para scripts y
trabajo por lotes: comprobar una carpeta de partituras, convertir un montón de archivos MusicXML o renderizar
el audio de una biblioteca.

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

## Comandos

- **check** lee cada partitura y enumera lo que no pudo entender, con línea y columna. Con
  `--left-out` también enumera, como notas que no hacen fallar la comprobación, los ajustes y
  comandos que el texto conserva, pero que la partitura ni muestra ni reproduce.
  Las cosas que el lector guarda pero no dibuja no son problemas. Un comando que no conoce es un
  Advertencia, a menos que el archivo `\include`s tenga otro que pueda definirlo.
- **convert** importa un archivo de otro tipo y escribe texto LilyPond, con `-o` o en la salida
  salida; cuando `-o` nombra otro formato (`.musicxml`, `.mid`, `.pdf`, `.mp3`, cualquier cosa
  `export` escribe), la música continúa. `--piece N` elige un fragmento de un archivo LaTeX
  que sostiene varios. Se necesitan escaneos (PDF, PNG, JPG, TIFF, SVG)
  [Audiveris](https://audiveris.github.io/audiveris/) instalado; grabaciones (WAV, MP3, FLAC,
  Ogg) se escriben como una sola voz. Un archivo exportado por Euterpes recupera su partitura exacta
  ([la copia que contiene](import-export.md#una-copia-de-la-partitura-en-cada-archivo)).
- **export** escribe una imagen (`.pdf`, `.png`, `.jpg`, `.svg`), MIDI, audio, MusicXML
  (`.musicxml` o `.xml`) o copia del texto, con el sufijo de `-o`. El expediente lleva una copia.
  de la partitura a menos que se proporcione `--no-copy`, y lo que el formato no puede contener de esta partitura es
  anotado en el error estándar (bajo `"loses"` con `--json`).
  Los cuadros están pintados por el propio grabador del programa; con `--engraver lilypond` y `.pdf`,
  `.png` o `.svg` se configura mediante [LilyPond](lilypond.md) en su lugar (entregue `--lilypond PATH` cuando
  no está en `PATH`). Una imagen de varias páginas se escribe como `name-1`, `name-2`, etc.
- **render** escribe la interpretación como un archivo WAV de 16 bits, o como un MP3 mono de 192 kbit/s en
  44,1 kHz cuando `-o` termina en `.mp3`. MP3 necesita el codificador `lameenc`, que se envía con el
  programa; si falta el comando lo dice y sale con 1. `--soundfont FILE.sf2`
  lo reproduce con su propio [soundfont](soundfonts.md) (`--preset BANK:PROGRAM`, por defecto
  primero); si el archivo no es utilizable, se informa y el comando termina con 1.

- **info** indica lo que contiene una partitura: su título y compositor, el número de compases, las indicaciones de compás, la armadura, las marcas de tempo, su duración en segundos y los problemas que indicaría `check`
  en una lista, y para cada pentagrama su nombre, sus notas más baja y más alta y, cuando tiene asignado
  un instrumento, cuántas notas quedan fuera del rango de ese instrumento.
- **transpose** escribe la partitura transpuesta `--to` por tecla (`D`, `Bb`, `F#m`, `c minor`) o por
  un `--interval`: calidad y número, arriba o abajo, como `"up M3"`, `"down P5"`, `+m2` o
  `--interval=-A4` (P perfecto, M mayor, m menor, La aumentado, re disminuido). la clave
  las firmas también se mueven; todo lo demás en el texto se mantiene tal como está escrito.
- **part** enumera los pentagramas de una partitura o, con `--staff` y el número o nombre de un pentagrama,
  escribe ese pentagrama como una partitura propia: el texto con los otros pentagramas eliminados, por lo que
  se mantienen las ligaduras de expresión, la letra y el encabezado, como en *Extraer parte* de la pestaña Instrumentos.
- **library** trabaja con la [biblioteca](library.md), la del programa salvo que `--root FOLDER`
  nombra a otro. `list` muestra cada pieza bajo sus carpetas; `add FILE` agrega un archivo `.ly`, o
  cualquier cosa que lea `convert`, con su PDF, MIDI y audio, `--folder` para colocarlo
  (`romantic/chopin`, escrito en kebab-case) y `--title` y `--composer` anulando lo que
  indique el archivo; `move PIECE-OR-FOLDER INTO` mueve una pieza (por su identificador) o una carpeta, con `/`
  como nivel superior; `render-audio` vuelve a renderizar el audio de cada pieza.

`--version` imprime la versión y sale. `--json` va antes del comando. Cada comando responde con un objeto como
`{"ok": true, "written": "piece.pdf"}` o `{"ok": false, "error": "..."}`; `check` respuestas
con los problemas de cada archivo.

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Todo salió bien. |
| 1 | Una partitura tiene problemas, falta un archivo o no se pudo crear un archivo. |
| 2 | Los argumentos estaban equivocados. |

No se envía nada a ninguna parte: la línea de comando lee y escribe solo los archivos que usted nombra.
