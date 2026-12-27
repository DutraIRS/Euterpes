# Línea de comandos

`euterpes-cli` hace sin ventana lo que el programa hace con una. Se instala junto a
`Euterpes.exe` (y como `euterpes-cli` con `pip install`), y está pensado para scripts y
trabajo por lotes: comprobar una carpeta de partituras, convertir un montón de archivos MusicXML o generar
el audio de una biblioteca.

```
euterpes-cli check piece.ly                      # problems; exit code 1 if there are any
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MEI, ABC, MIDI, LaTeX, a scan or a recording
euterpes-cli convert take.mp3 -o take.musicxml   # any format to any other, through LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # the sound (.wav, .flac, .mp3 or .ogg); add --soundfont your.sf2 for your own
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
  Las cosas que el lector conserva pero no dibuja no son problemas. Un comando que no conoce es un
  aviso, a menos que el archivo incluya con `\include` otro que pueda definirlo. Una llamada a uno de los [comandos silenciosos](score-text.md#silent-commands) propios de Euterpes en un archivo sin el bloque que los define es un aviso: LilyPond no podría ejecutar ese archivo.
- **convert** importa un archivo de otro tipo y escribe texto LilyPond, en `-o` o en la salida
  estándar; cuando `-o` indica otro formato (`.musicxml`, `.mid`, `.pdf`, `.mp3`, cualquiera que
  escriba `export`), la música se convierte también a ese formato. `--piece N` elige un fragmento de un archivo LaTeX
  que contiene varios, una melodía de un cancionero ABC, una pieza de un archivo MEI o una parte de un PDF que imprime varias. Los escaneos (PDF, PNG, JPG, TIFF, SVG) los lee
  [homr](https://github.com/liebharc/homr), que viene con Euterpes; las grabaciones (WAV, MP3, FLAC,
  Ogg) se escriben como una sola voz. Un archivo exportado por Euterpes devuelve su partitura exacta
  ([la copia que contiene](import-export.md#una-copia-de-la-partitura-en-cada-archivo)). De un escaneo se nombran los compases que conviene comparar con la página (`doubtful_bars` con `--json`), las páginas de las que no se leyó música (`unread_pages`) y lo que falta en una página cuando falló el lector de sus palabras o de alguno de sus signos (`left_out`: la página y lo que falta), sea cual sea el formato que indique `-o`; si indica un formato distinto de LilyPond, se dice también lo que ese formato no puede contener (`loses`).
- **export** escribe una imagen (`.pdf`, `.png`, `.jpg`, `.svg`), MIDI, audio (`.wav`, `.flac`,
  `.mp3`, `.ogg`), MusicXML (`.musicxml` o `.xml`) o una copia del texto, según la extensión de `-o`. El archivo lleva una copia
  de la partitura salvo que se indique `--no-copy`, y lo que el formato no puede guardar de esta partitura se
  indica en la salida de errores (en `"loses"` con `--json`).
  Un PDF contiene todas las partituras de un `\book`, una tras otra, en la hoja y con los márgenes
  que fija el `\paper` del archivo; los demás formatos toman la primera.
  Las imágenes las dibuja el motor de grabado propio del programa; con `--engraver lilypond`, un `.pdf`,
  `.png` o `.svg` lo compone [LilyPond](lilypond.md) (indica `--lilypond PATH` cuando
  no está en el PATH). Una imagen de varias páginas se escribe como `name-1`, `name-2`, etc.
- **render** escribe la interpretación como un archivo WAV de 16 bits, como un archivo FLAC con las
  mismas muestras en cerca de la mitad de espacio cuando `-o` termina en `.flac`, como un MP3 mono
  de 192 kbit/s a 44,1 kHz cuando `-o` termina en `.mp3`, o como Ogg Vorbis cuando termina en
  `.ogg`. MP3 necesita el codificador `lameenc` y Ogg el paquete `soundfile`, que vienen con el
  programa; si falta uno, el comando lo indica y sale con 1. `--soundfont FILE.sf2`
  la toca con tu propio [soundfont](soundfonts.md) (`--preset BANK:PROGRAM`, por defecto el
  primero); si el archivo no se puede usar, se informa y el comando sale con 1.

- **info** indica lo que contiene una partitura: su título y compositor, el número de compases, las indicaciones de compás, la tonalidad, las indicaciones de tempo, su duración en segundos, el número de problemas del texto y, para cada pentagrama, su nombre, sus notas más grave y más aguda y, cuando lleva el nombre de
  un instrumento, cuántas notas quedan fuera del registro de ese instrumento.
- **transpose** escribe la partitura transpuesta a una tonalidad con `--to` (`D`, `Bb`, `F#m`, `c minor`) o por
  un intervalo con `--interval`: especie y número, hacia arriba o hacia abajo, como `"up M3"`, `"down P5"`, `+m2` o
  `--interval=-A4` (P justo, M mayor, m menor, A aumentado, d disminuido). Las
  armaduras también cambian; todo lo demás en el texto se conserva tal como está escrito.
- **part** enumera los pentagramas de una partitura o, con `--staff` y el número o nombre de un pentagrama,
  escribe ese pentagrama como una partitura aparte: el texto sin los demás pentagramas, de modo que
  conserva las ligaduras de expresión, la letra y la cabecera, como hace *Extraer parte* de la pestaña Instrumentos.
- **library** trabaja con la [biblioteca](library.md), la del programa salvo que `--root FOLDER`
  indique otra. `list` muestra cada pieza bajo sus carpetas; `add FILE` añade un archivo `.ly`, o
  cualquier cosa que lea `convert`, con su PDF, MIDI y audio; `--folder` lo coloca
  (`romantic/chopin`, escrito en kebab-case) y `--title` y `--composer` sustituyen lo que
  diga el archivo; `move PIECE-OR-FOLDER INTO` mueve una pieza (por su identificador) o una carpeta, siendo `/`
  el nivel superior; `render-audio` vuelve a generar el audio de cada pieza.

`--version` muestra la versión y sale. `--json` va antes del comando. Un comando que escribe un archivo responde con un objeto como `{"ok": true, "written": "piece.pdf"}`; `info`, `part` sin `--staff` y `library list` responden con lo que encontraron, y `check` con los problemas de cada archivo. Un fallo es `{"ok": false, "error": "..."}`.

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Todo salió bien. |
| 1 | Una partitura tiene problemas, falta un archivo o no se pudo crear un archivo. |
| 2 | Los argumentos eran incorrectos. |

No se envía nada a ninguna parte: la línea de comandos lee y escribe solo los archivos que indicas.
