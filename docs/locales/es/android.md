# Euterpes en Android

Euterpes se ejecuta en tabletas y teléfonos Android mediante **Chaquopy**, que integra Python en una aplicación Android normal:
las pantallas nativas en Kotlin y Jetpack Compose, dispuestas como en el escritorio, controlan el mismo núcleo Python
sin depender de Qt a través de [`euterpes.mobile`](../../../euterpes/mobile.py). La decisión está documentada en
[ADR 7](../../adr/007-android-with-chaquopy.md).

## Estado (alfa, tabletas primero, teléfonos iniciados)

Comprobado en un emulador del tamaño de una tableta (1280 × 800 dp, horizontal), claro y oscuro, 23 de noviembre de 2026:

- **La ventana** como la del escritorio: el carril de páginas (Donar y Opciones al pie), la página,
  y la barra inferior (reproducir, detener, tempo de 25 a 200 %, el metrónomo, el compás y tiempo, sonido).
- **Escribir:** la cinta (pestañas Escribir, Marcas, Partitura, Instrumentos y Ver; Nuevo, Abrir,
  Guardar, Importar, Grabar y Exportar a su derecha), el texto LilyPond coloreado como en el escritorio con su pestaña deslizante, y el
  partitura grabada por el propio grabador de Euterpes en hojas A4 con márgenes de 2 cm: pellizcar para ampliar, arrastrar para
  desplazar, ajustar, cambiar de página y un cursor que sigue la reproducción. La partitura es clara sea cual sea el
  tema del programa, como en el escritorio.
- **Edición, armar y aplicar, como en el escritorio** ([ADR 9](../../adr/009-read-and-edit.md)):
  un símbolo de la cinta se arma y permanece pulsado, una línea bajo la cinta indica qué está
  armado y cada toque en una nota lo aplica; el mismo símbolo otra vez, o *Detener*, lo desarma.
  Un valor de nota escribe donde tocas el pentagrama y cambia la duración de la nota que
  pulsas. Ligados, horquillas y signos de octava requieren dos toques, el primero en la primera
  nota y el segundo en la última, igual que las repeticiones para la primera y la última nota
  de sus compases. La pestaña Escribir incluye Mover, las herramientas de compás, valores de
  nota, silencios, alteraciones y el Portapapeles (con Borrar, una tecla en el escritorio). En
  el escritorio, los valores de nota, silencios y alteraciones están en su propia pestaña
  Notas. La pestaña Marcas contiene articulaciones, adornos, dinámicas, palabras, repeticiones
  y pedal; la pestaña Partitura, claves, tonalidades (*Otra tonalidad…* enumera las treinta) y
  compases. Una pulsación larga nombra un símbolo. Un teléfono muestra una sección de una
  pestaña cada vez, con su nombre en una fila bajo ella.
- **Palabras:** *Letra* o *Acorde* se arma; un toque en una nota abre un cuadro bajo ella, como
  en el escritorio, y desarma la herramienta. En la letra, Espacio pasa a la siguiente nota
  y un guion une la sílaba con la siguiente; la tecla Listo o ✓ del teclado escribe y cierra;
  ‹ y › van hacia atrás y adelante (Shift+Tab y Tab con un teclado conectado); ✕ cierra sin
  escribir. En un teléfono, las barras se ocultan mientras el cuadro está abierto.
- **Elegir notas:** sin ninguna herramienta armada, un toque elige una nota. Pulsa y suelta para
  añadir una nota a la selección; mantén pulsado y arrastra para trazar un rectángulo (con una
  herramienta armada, el rectángulo aplica la herramienta a cada nota interior). Solo Cortar,
  Copiar, Pegar, Borrar y Duplicar actúan sobre lo elegido, como los comandos de selección del
  escritorio: nunca se arman.
- **Mover:** la mano de la pestaña Escribir se arma y un dedo sobre una nota la arrastra: arriba
  o abajo para cambiar la altura (que se indica mientras la mueves), a los lados para su
  posición temporal en su propia voz, o al otro pentagrama de un piano. Una nota de la
  selección mueve toda la selección. Arrastrar en cualquier otro lugar sigue moviendo la
  página.
- **Compases:** se arma *Este pentagrama* o *Todos los pentagramas* y las líneas divisorias
  muestran signos ⊕: toca uno para añadir ahí un compás, toca un compás para elegirlo (se
  tintará; mantén pulsado para llegar hasta otro) y arrastra un compás hacia los lados sobre
  otro para moverlo. El menú *Acciones de compás* inserta, duplica, elimina, vacía o mueve los
  compases elegidos.
- Las herramientas son las del escritorio (`euterpes/core/editing/`). Deshacer y Rehacer
  permanecen arriba sea cual sea la pestaña. El panel de texto también se puede editar: la
  partitura sigue los cambios cuando se pausa la escritura.
- **Instrumentos**, la pestaña que sustituyó a la página Composición, como en el escritorio:
  añade un pentagrama para uno de los instrumentos o cambia el de un pentagrama (nombre, sonido,
  clave y transposición). Extraer parte y Transponer aparecen, pero aún no se pueden usar.
- **Tres formas de mostrar la partitura**, como en el escritorio, en la pestaña Ver: *Páginas*
  (hojas del papel elegido), *Desplazamiento* (una tira larga, cuyas líneas ocupan el ancho de la
  vista con el zoom actual y se vuelven a disponer al acercar o alejar) y *Seguir* (una línea
  interminable sin los títulos, que se desliza dejando el cursor inmóvil a un quinto del
  principio; la clave, la tonalidad y el compás permanecen a la izquierda sobre los compases que
  pasan). *Velocidad constante*, en la barra inferior, espacia las notas por tiempo para que el
  cursor se mueva a una sola velocidad en cualquiera de las tres formas. La elección se guarda.
- **Editar o leer:** *Editar* (al lado de Deshacer) cambia entre editar y leer la partitura:
  fuera de Editar, un dedo mueve la música en cualquier dirección y la impulsa, dos pellizcan
  para ampliar, un doble toque amplía o vuelve al ancho de la hoja, y no se elige ni se arma
  nada. Un teléfono muestra las pestañas de la cinta solo en Editar.
- **Nuevo y Guardar**, como en el escritorio: Nuevo comienza desde la breve melodía del escritorio; un paquete
  La pieza se abre como una copia, por lo que su primer guardado solicita un título y lo mantiene como propio del jugador.
  en *Mis partituras* en la biblioteca (sus imágenes con ellas), y luego guarda y escribe allí. un
  estrella antes del título marca los cambios no guardados, y Nuevo o al abrir una pieza pregunta primero si desea
  salvarlos.
- **Exportar**, la lista del escritorio, cada uno pregunta dónde con el selector de archivos de Android: PDF en el
  papel elegido con números de página, encabezado y pie de página, una imagen alta PNG o SVG (la SVG lleva el
  glifos musicales como contornos y las imágenes dentro de ellos, por lo que no necesita fuente), MIDI, WAV (el
sintetizador aditivo del escritorio, llevado a Kotlin en `Rendering.kt`), MP3 (el mismo
  sonido, a 192 kbit/s, mediante LAME: `lameenc`, cuya rueda Chaquopy ha compilado para
  Android), MusicXML y una copia del texto LilyPond.
- **Biblioteca**, como la del escritorio: un cuadro de búsqueda (título, compositor, número o
  carpeta), el árbol de carpetas, los detalles de la pieza elegida con *Abrir esta pieza*
  y sus páginas (hasta doce, tomadas de su PDF o grabadas por el núcleo si no existe). Una
  pulsación larga crea, cambia el nombre, mueve (*Mover a…*, en vez de arrastrar) o elimina
  categorías y piezas; eliminar una pieza borra sus archivos porque Android no tiene
  papelera. *Añadir pieza…* lee un archivo LilyPond, MusicXML, MIDI o LaTeX y pide sus
  detalles. La biblioteca vive en el almacenamiento de la aplicación: no se puede elegir su
  carpeta. Un teléfono muestra los detalles bajo el árbol y las páginas a pantalla completa
  (*Vista previa*).
- **Práctica**, como en el escritorio: elige tu parte; *Espérame* o *Mantener el tempo*; oye
  también tu parte, haz sonar las notas que tocas, cualquier octava; repite compases, empieza
  más lento y acelera; Iniciar, Detener y Reiniciar (el Reproducir de la barra hace lo mismo);
  notas evaluadas coloreadas en la partitura, las esperadas en el color de acento; el
  resultado, la última nota y *Qué practicar a continuación*, guardados en el dispositivo.
  Se toca en el piano en pantalla (cinco octavas en una tableta, dos con flechas en un
  teléfono), con el tempo de la barra inferior y la cuenta previa del Metrónomo. El servicio
  de práctica del escritorio la evalúa (`euterpes/services/app_practice.py`) con un reproductor
  silencioso; la aplicación hace sonar las partes que deben oírse a partir de un archivo MIDI
  sincronizado con él. La entrada puede ser las teclas en pantalla, un teclado MIDI (USB o
  Bluetooth, mediante el servicio MIDI de Android) o el micrófono, una voz; *Calibrar* mide el
  retardo de entrada tocando al ritmo de los clics. *En la partitura* muestra como sombra las
  notas tocadas, hace pulsar la nota actual y dibuja las duraciones como barras; Opciones
  guarda los efectos al pulsar una nota (vibración, halo, brillo, chispas, estrellas,
  corazones, fuegos artificiales), su paleta y el aspecto del cursor (barra, punto, punto que
  rebota, emoji), como en el escritorio. *Grabar esta ejecución* la guarda en el dispositivo,
  con el sonido del micrófono si es la entrada; *Grabaciones…* la reproduce sobre la partitura,
  enumera los errores, cambia el nombre, elimina y exporta su sonido como WAV o MP3. No se
  puede exportar vídeo.
- **Herramientas:** el Afinador y el Metrónomo en una página del carril. Desliza a la izquierda
  desde el Afinador para llegar al Metrónomo, a la derecha para volver, o toca sus nombres en
  el título, que indica cuál se muestra. La varilla del péndulo y el dial del afinador se
  arrastran desde ellos mismos.
- **Metrónomo**, como en el escritorio: arrastra la varilla del péndulo para fijar el tempo
  (silenciosa mientras se mantiene pulsada, marcando desde el lugar donde se suelta), tócala
  para detenerlo; de 30 a 250 pulsos por minuto, pulsos por compás, acento, tempo por toques y
  una cuenta previa de hasta cuatro compases antes de la partitura. Es el único metrónomo de la
  barra inferior: mientras suena la partitura marca sus pulsos (bloques de madera escritos en
  el archivo MIDI que se reproduce) y, en los demás casos, marca por sí solo.
- **Afinador**, como en el escritorio: la rueda de notas, que se gira arrastrándola o tocando
  junto al visor o los botones de paso, con la aguja de centésimas dentro y *Escuchar* en el
  centro; *Fijar como nota objetivo*; La4 de 400 a 480 Hz; el tono de referencia, mantenido o
  pulsado, para las cuerdas de cada instrumento o cualquier nota; y el gráfico y resumen de la
  sesión. El detector de altura YIN (`euterpes/dsp/pitch.py`, en Kotlin en `Listening.kt`)
  escucha de 40 a 4300 Hz; el núcleo guarda la sesión. Salir del afinador detiene la escucha y el
  tono. Android solicita el micrófono la primera vez; no se guarda nada de lo escuchado.
- **Mute global del micrófono** en la barra inferior, como en el escritorio: silenciado, no escucha nada.
- **Opciones**, en las páginas del escritorio. *General*: nombres de notas (letras o solfeo),
  empezar con la última pieza, la copia de la partitura guardada en los archivos exportados
  (no en PDF) y el aviso de lo que no puede contener un formato, Donar. *Apariencia*: temas,
  acento, colores propios para texto y selección, tema de la partitura, tamaño y saltos de
  línea del editor. *Vista de la partitura*: papel, orientación, márgenes y espaciado (las hojas
  de una tableta y el PDF; un teléfono adapta la música al ancho), y notas coloreadas para
  leerlas. *Práctica*: modo, entrada e interruptores de la ejecución, bucle lento, retardo de
  entrada, efectos y cursor. *Sonido*: silencio, mute del micrófono, cuenta previa, altura de
  La4 y retraso de la imagen respecto al sonido (de 0 a 500 ms, ajustado de oído con el
  metrónomo). Aquí no están el idioma, la carpeta de biblioteca, la comprobación de
  actualizaciones, la elección del micrófono ni las fuentes de sonido del escritorio.
- **Tamaño de la partitura impresa** es un porcentaje del tamaño físico automático del pentagrama, aparte del zoom de la pantalla. Un valor mayor puede necesitar más páginas de PDF; un sistema demasiado alto para una hoja se reduce para que quepa. En un teléfono, la hoja en pantalla es más estrecha que el papel elegido para el PDF.
- **Abreviar los nombres de los instrumentos después de la primera página**, desactivado al principio: usa el `shortInstrumentName` entre comillas de un pentagrama en las páginas siguientes de la vista y del PDF; los sistemas de la primera página y los pentagramas sin nombre corto conservan el nombre completo.
- **Decoración de página**, en *Opciones ▸ Vista de la partitura* y en la pestaña Partitura de la página Escribir, se aplica a la vista de páginas y al PDF: la posición del número de página o ninguno, si se numera la primera página y el primer número. Las plantillas de encabezado y pie aceptan `{title}`, `{composer}`, `{page}` y `{pages}`; el encabezado empieza en la segunda página.
- **El viaje de Orfeo**, la aventura del escritorio, ofrecida una vez al primer inicio y
  guardada en *Opciones ▸ General* (reanudar, reiniciar). La historia, el orden de sus once
  capítulos y lo que resuelve cada uno están en el núcleo (`euterpes/core/quest.py`), compartido
  con el escritorio; la aplicación adapta cada tarea al uso táctil, destaca el control que hay
  que usar y vigila si se ha completado. En un teléfono, la tarjeta se contrae hasta quedar en la
  tarea en cuanto avanzas más allá de ella.
- **Vistas del ritmo**, como en el escritorio: además del péndulo, un compás de ritmos, un balanceo
  bola y círculo (Metrónomo, *Ver*); un toque en ellos inicia y detiene el metrónomo.
- **El ícono** es adaptable, hecho a partir del dibujo del escritorio (`tools/lyre.svg`) por
  `tools/make_icon.py`: el lanzador lo enmascara según su propia forma y los íconos temáticos tiñen la lira.
- **Teléfonos** (primero el retrato; una aplicación, que toma el diseño del teléfono en una pantalla más estrecha que
  600 dp o menos de 480 dp, y cambia inmediatamente cuando se gira una tableta o se abre un teléfono):
  Escribir, Práctica, Herramientas, Biblioteca y Opciones (≡) en la parte inferior, con accesos
  directos al Afinador y al Metrónomo en la barra de controles; una delgada barra superior con
  el nombre de la página (el título de la partitura en Escribir, con Editar, Deshacer, Rehacer,
  el texto y los comandos de archivo; en Herramientas, los dos nombres para cambiar entre
  ellas);
  las pestañas de la cinta a lo largo del pie de Escribir, cada una abriendo una fila de sus
  secciones (Marcas: Articulaciones, Adornos, Dinámicas, etc.) y, sobre ella, los símbolos de la
  sección elegida,
  la partitura sigue visible para pulsar notas; el texto ocupa el lugar de la partitura; y la partitura
  grabado en papel de 100 mm de ancho, por lo que el pentagrama mantiene un tamaño legible y la música fluye hacia
  la pantalla. Reproducir, detener, dónde está la música, el afinador, el metrónomo, el tempo (su menú contiene
  el interruptor del metrónomo), el micrófono y el sonido permanecen a la vista. La Biblioteca fija los detalles
  debajo del árbol; los controles del Metrónomo se ajustan y las tarjetas del Afinador se desplazan.

Todavía no en Android: editar títulos en la partitura, extraer partes, nombrar, ordenar y
eliminar pentagramas, comprobar registros y transponer; en Práctica, elegir compases de bucle
en la partitura y exportar una grabación como vídeo; las fuentes de sonido del escritorio (la
reproducción usa el sintetizador General MIDI de Android y el tono del afinador es el sencillo),
importar en la página Escribir y desde escaneos y grabaciones, traducciones, y un teléfono
horizontal con diseño para paisaje.

## Edificio

Antes de compilar hay que generar las ruedas de LAME con NDK 30.0.16248370. Consulte las
[instrucciones de compilación actuales](../../android.md#building).

El proyecto Gradle vive en `android/`.

- Abra `android/` en Android Studio o ejecute `gradlew assembleDebug` allí con un JDK 17 o posterior
  y el SDK Android (API 36). En Windows, por ejemplo:
  `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…` luego `gradlew assembleDebug`.
- La versión de la aplicación es la del programa, leída de `euterpes/__init__.py`.
- El `pip` de Chaquopy instala las ruedas locales de LAME durante la compilación y necesita
  Python 3.13 en la computadora, igual que la aplicación. Si el `python`
  predeterminado es otro, establece `euterpes.buildPython=<path to a python>` en
  `android/local.properties`.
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
| Páginas | `WritePage.kt`, `LibraryPage.kt`, `ToolsPage.kt` |
| Biblioteca | `LibraryDialogs.kt`, `LibraryPreview.kt` |
| Práctica | `PracticePage.kt`, `Practice.kt`, `Piano.kt`, `MidiKeys.kt`; `euterpes/services/app_practice.py` |
| Herramientas | `MetronomePage.kt`, `BeatViews.kt`; `TunerPage.kt`, `TunerDial.kt`, `TunerChart.kt` |
| El dibujo de la partitura y el cursor | `ScoreView.kt`, `Engraving.kt` |
| Estado y llamadas a Python | `AppState.kt`, `Python.kt` |
| Sonido: reproducción, clics, el tono | `Player.kt`, `Sound.kt` |
| Escucha: el micrófono y el rastreador de tono YIN | `Listening.kt` (pruebas en `app/src/test/`) |
| Exportar: dibujo PDF y PNG, contornos de glifos para SVG; Representación WAV | `Exports.kt`, `Rendering.kt` |
| El escritor SVG (núcleo compartido) | `euterpes/core/engraving/svg.py` |
| La aventura: historia y reglas; sus palabras para pantallas táctiles; su tarjeta | `euterpes/core/quest.py`; `mobile.py`; `Quest.kt`, `QuestCard.kt` |
| Colores y widgets copiados desde el escritorio | `Theme.kt`, `Widgets.kt` |
| Pruebas de fachada | `tests/test_mobile.py` |
