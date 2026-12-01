# Euterpes en Android

Euterpes se ejecuta en tabletas y teléfonos Android mediante **Chaquopy**, que integra Python en una aplicación Android normal:
las pantallas nativas en Kotlin y Jetpack Compose, dispuestas como en el escritorio, controlan el mismo núcleo Python
sin depender de Qt a través de [`euterpes.mobile`](../../../euterpes/mobile.py). La decisión está documentada en
[ADR 7](../../adr/007-android-with-chaquopy.md).

## Estado (alfa, tabletas primero, teléfonos iniciados)

Comprobado en un emulador del tamaño de una tableta (1280 × 800 dp, horizontal), claro y oscuro, 23 de noviembre de 2026:

- **La ventana** como la del escritorio: el carril de páginas (Donar y Opciones al pie), la página,
  y la barra inferior (reproducir, detener, tempo de 25 a 200 %, el metrónomo, el compás y tiempo, sonido).
- **Escribir:** la cinta (pestañas Escribir, Marcas, Puntuación y Ver; Nuevo, Abrir, Guardar, Importar, Grabar y
  Exportar a su derecha), el texto LilyPond coloreado como en el escritorio con su pestaña deslizante, y el
  partitura grabada por el propio grabador de Euterpes en hojas A4 con márgenes de 2 cm: pellizcar para ampliar, arrastrar para
  desplazar, ajustar, cambiar de página y un cursor que sigue la reproducción. La partitura es clara sea cual sea el
  tema del programa, como en el escritorio.
- **Edición, como en el escritorio:** toque una nota para elegirla (cambia el color de acento), luego una
  símbolo de la cinta: los valores de nota, silencios y alteraciones de la pestaña Escritura, Altura (arriba o abajo
  un tono o una octava), *Agregar una nota* (de C a B después de la elegida) y el portapapeles; la pestaña Marcas
  articulaciones, adornos, dinámicas, horquillas y palabras; el tempo, las repeticiones, el pedal,
  claves, claves (*Otra clave…* enumera las treinta) y metros. Una pulsación larga nombra un símbolo. el
  Los comandos son propios del escritorio (`euterpes/core/lilypond/commands.py`). Deshacer y Rehacer permanecen en
  la parte superior cualquiera que sea la pestaña. El panel de texto también es editable: la partitura sigue una vez que se detiene la escritura.
- **Editar o leer:** *Editar* (al lado de Deshacer) cambia entre elegir notas con un toque y leer
  la partitura: fuera de Editar, un dedo mueve la música en cualquier dirección y la arroja, dos pellizcos, un
  Al tocar dos veces, se acerca o vuelve al ancho de la hoja y no se elige nada. Un teléfono muestra el
  pestañas de la cinta solo en Editar.
- **Nuevo y Guardar**, como en el escritorio: Nuevo comienza desde la breve melodía del escritorio; un paquete
  La pieza se abre como una copia, por lo que su primer guardado solicita un título y lo mantiene como propio del jugador.
  en *Mis partituras* en la biblioteca (sus imágenes con ellas), y luego guarda y escribe allí. un
  estrella antes del título marca los cambios no guardados, y Nuevo o al abrir una pieza pregunta primero si desea
  salvarlos.
- **Exportar**, la lista del escritorio, cada uno pregunta dónde con el selector de archivos de Android: PDF en A4
  hojas con márgenes de 2 cm y números de página, una imagen alta PNG o SVG (la SVG lleva el
  glifos musicales como contornos y las imágenes dentro de ellos, por lo que no necesita fuente), MIDI, WAV (el
sintetizador aditivo del escritorio, llevado a Kotlin en `Rendering.kt`), MusicXML y una copia
  del texto LilyPond. MP3 aparece en la lista pero dice por qué no se puede escribir: Android no tiene MP3
  codificador.
- **Biblioteca:** las piezas incluidas, copiadas en el almacenamiento de la aplicación la primera vez que se inicia, como el
  árbol de carpetas del escritorio (época, autor, pieza); toque una pieza para ver sus detalles y nuevamente para abrirla.
- **Metrónomo:** el péndulo del escritorio. Arrastre el joystick para establecer el tempo (en silencio mientras lo mantiene presionado,
  latiendo desde donde se suelta), tóquelo para detenerlo; 30 a 250 por minuto, pulsaciones por compás, acento,
  toque el tempo. Es el mismo metrónomo que el del compás inferior, donde un pequeño péndulo oscila mientras
  marca, en cualquier página.
- **Afinador:** escucha como en el escritorio: el detector de altura YIN (`euterpes/dsp/pitch.py`, implementado en
  Kotlin en `Listening.kt`) encuentra la nota tocada y la aguja muestra sus centavos, contra la
  nota más cercana o la elegida; y el tono de referencia, sostenido o golpeado, para cada instrumento.
  cuerdas o cualquier nota, con A4 de 400 a 480 Hz. Android pide el micrófono el primero
  tiempo; nada de lo escuchado se guarda.
- **Mute global del micrófono** en la barra inferior, como en el escritorio: silenciado, no escucha nada.
- **Opciones**, una página como en el escritorio: los seis temas, el retraso de la imagen detrás del sonido
  (0 a 500 ms: el cursor y cada vista del ritmo esperan el sonido, configurado de oído con el
  tictac del metrónomo), Donar y cuál es el programa.
- **Vistas del ritmo**, como en el escritorio: además del péndulo, un compás de ritmos, un balanceo
  bola y círculo (página Metrónomo, *Ver*); un toque en ellos inicia y detiene el metrónomo.
- **El ícono** es adaptable, hecho a partir del dibujo del escritorio (`tools/lyre.svg`) por
  `tools/make_icon.py`: el lanzador lo enmascara según su propia forma y los íconos temáticos tiñen la lira.
- **Teléfonos** (primero el retrato; una aplicación, que toma el diseño del teléfono en una pantalla más estrecha que
  600 dp o menos de 480 dp, y cambia inmediatamente cuando se gira una tableta o se abre un teléfono):
  Escritura, Práctica, Composición, Biblioteca y Opciones (≡) en la parte inferior, el Afinador y el
  Metrónomo que se abre desde la barra de controles; una delgada barra superior con el nombre de la página (el
  título de la partitura en Escribir), Editar, Deshacer, Rehacer, el texto y los comandos de archivo;
las pestañas de la cinta a lo largo del pie de Write, cada una abriendo sus grupos en un panel sobre la barra,
  la partitura sigue visible para pulsar notas; el texto ocupa el lugar de la partitura; y la partitura
  grabado en papel de 100 mm de ancho, por lo que el pentagrama mantiene un tamaño legible y la música fluye hacia
  la pantalla. Reproducir, detener, dónde está la música, el afinador, el metrónomo, el tempo (su menú contiene
  el interruptor del metrónomo), el micrófono y el sonido permanecen a la vista. La Biblioteca fija los detalles
  debajo del árbol; Los controles del metrónomo y del afinador se ajustan.

Todavía no en Android: letras y títulos de la cinta, arrastrar notas, elegir varias notas a la vez
una vez, Práctica, Composición, el escritorio
fuentes de sonido (la reproducción usa el sintetizador General MIDI de Android), MP3, el afinador
resumen de gráficos y sesiones, modos de importación, desplazamiento y seguimiento, traducciones y un teléfono
en su lado dispuesto para el paisaje
(ver [teléfonos](../../../android/PHONES.md)).

## Edificio

El proyecto Gradle vive en `android/`.

- Abra `android/` en Android Studio o ejecute `gradlew assembleDebug` allí con un JDK 17 o posterior
  y el SDK Android (API 35). En Windows, por ejemplo:
  `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…` luego `gradlew assembleDebug`.
- La compilación copia el paquete `euterpes` del repositorio en la aplicación, sin `ui/`, el escritorio.
  adaptadores y la línea de comando, y la fuente Bravura y el ícono como recursos Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` lo coloca en un dispositivo o
  emulador. Para probar un diseño de tableta en un emulador de teléfono: `adb shell wm size 2560x1600` y
  `adb shell wm density 320` (deshacer con `wm size reset` y `wm density reset`, lo que trae
  recuperar el diseño del teléfono mientras se ejecuta la aplicación).

## Dónde vive el código

| Pieza | Ubicación |
|---|---|
| La fachada que llama Kotlin (biblioteca, grabado, MIDI, metrónomo y afinador) | `euterpes/mobile.py` |
| El diseño de página compartido con la vista de página del escritorio | `euterpes/core/engraving/pages.py` |
| Rutas Android (`IS_ANDROID`, la carpeta privada de la aplicación) | `euterpes/paths.py` |
| La ventana: barandilla, barra inferior, Opciones; qué diseño | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| La ventana de un teléfono: barra superior, páginas en la parte inferior, controles | `Phone.kt` |
| Páginas | `WritePage.kt`, `LibraryPage.kt`, `MetronomePage.kt`, `TunerPage.kt` |
| El dibujo de la partitura y el cursor | `ScoreView.kt`, `Engraving.kt` |
| Estado y llamadas a Python | `AppState.kt`, `Python.kt` |
| Sonido: reproducción, clics, el tono | `Player.kt`, `Sound.kt` |
| Escucha: el micrófono y el rastreador de tono YIN | `Listening.kt` (pruebas en `app/src/test/`) |
| Exportar: dibujo PDF y PNG, contornos de glifos para SVG; Representación WAV | `Exports.kt`, `Rendering.kt` |
| El escritor SVG (núcleo compartido) | `euterpes/core/engraving/svg.py` |
| Colores y widgets copiados desde el escritorio | `Theme.kt`, `Widgets.kt` |
| Pruebas de fachada | `tests/test_mobile.py` |
