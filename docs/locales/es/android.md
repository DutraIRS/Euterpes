# Euterpes en Android

Euterpes se ejecuta en tabletas y teléfonos Android mediante **Chaquopy**, que integra Python en una aplicación Android normal:
las pantallas nativas en Kotlin y Jetpack Compose, dispuestas como en el escritorio, controlan el mismo núcleo Python
que usa el escritorio a través de la fachada sin Qt [`euterpes.mobile`](../../../euterpes/mobile.py). La decisión está documentada en
[ADR 7](../../adr/007-android-with-chaquopy.md).

## Estado (alfa, tabletas primero, teléfonos iniciados)

Comprobado en un emulador del tamaño de una tableta (1280 × 800 dp, horizontal), claro y oscuro, 23 de noviembre de 2026:

- **La ventana** como la del escritorio: la barra de páginas de la izquierda (Donar y Opciones al pie), la página,
  y la barra inferior (reproducir, detener, bucle, solo, tempo de 25 a 400 % en pasos de 5, el
  metrónomo, el compás y el tiempo, el sonido).
- **Reproducción**, como en el escritorio: fuera de Editar, un toque en la música pone el cursor
  en la nota que hay allí, y Reproducir empieza desde ella. *Bucle* repite los compases de las
  notas elegidas, sombreados en la partitura, hasta que se desactiva; una edición conserva los
  mismos compases. *Solo* reproduce un solo pentagrama, o todas las partes.
- **Soundfonts**, como en el escritorio (*Opciones ▸ Sonido*): añade cualquier archivo
  SoundFont 2 desde el teléfono, o descarga Ligero, Estándar, Superior o los juguetones de la
  lista del escritorio (la descarga se comprueba con el archivo que nombra la lista, y es la
  única vez que esto se conecta a internet, solo cuando se pide). La música suena con el sonido
  elegido, cada pentagrama con su propio instrumento cuando el soundfont lo tiene; las
  exportaciones WAV y MP3 también lo usan. El sintetizador propio de Android no puede cargar un
  soundfont, así que el teléfono genera primero el sonido de la partitura, con el sintetizador
  del escritorio, en un hilo propio: el sonido interno suena hasta que está listo (un mensaje
  muestra su avance), y luego le cede el paso en el mismo momento de la música. El sonido se
  escribe a medida que se genera, de modo que una partitura larga no necesita más memoria que una
  corta. Se guardan los tres últimos sonidos generados, así que volver a reproducir lo mismo
  empieza al instante. Las teclas en pantalla también tocan el sonido elegido, en la página
  Práctica, al grabar y al escribir una nota: sus notas se generan una vez en segundo plano
  cuando se elige el soundfont o su sonido (medio minuto o más) y se guardan, y el sonido
  interno suena hasta entonces.
- **Abrir con y Compartir:** un archivo LilyPond, MusicXML, MEI, ABC, MIDI o LaTeX abierto desde
  un gestor de archivos, o compartido desde otra aplicación, se abre en Euterpes como una partitura
  nueva. Una grabación (WAV, MP3, FLAC, Ogg, Opus, M4A o AAC), compartida desde una aplicación de
  grabación o elegida con *Importar* o *Añadir una pieza…*, se escucha en el teléfono como la
  escucha el escritorio, y las notas oídas se vuelven la partitura: una sola melodía, cantada o
  tocada en un solo instrumento, es lo que mejor sale. Los propios decodificadores de Android la
  convierten en sonido que lee el núcleo, y nada sale del teléfono.
  Un archivo con varias piezas, como puede tenerlas un documento LaTeX, pregunta cuál tomar,
  como el escritorio; también *Importar* y *Añadir una pieza…*. Un archivo LilyPond, abierto
  desde un gestor de archivos o con *Importar*, se abre tal cual, con su texto sin cambios, y
  *Guardar* escribe sobre él, como en el escritorio, allí donde Android deja escribir a
  Euterpes; en otro caso (un archivo compartido desde otra aplicación, por ejemplo) *Guardar* lo
  pone en la biblioteca. Un archivo fuera de la biblioteca conserva su texto, no sus anotaciones.
- **Partituras que incluyen archivos:** cuando un archivo LilyPond abierto así lee otros con
  `\include`, Android solo deja que Euterpes lea el archivo elegido, así que pide la carpeta donde
  está la partitura, o los propios archivos. Lee copias de ellos, guardadas en el almacenamiento
  privado de la aplicación, recuerda la carpeta para la próxima vez y nunca escribe en los archivos
  incluidos. *Guardar* en la biblioteca conserva el texto de la partitura, sin ellos.
- **Escribir:** la cinta (pestañas Escribir, Marcas, Partitura, Instrumentos y Vista; Nuevo, Abrir,
  Guardar, Importar, Escanear (cuando la aplicación tiene sus modelos), Grabar y Exportar a su derecha), el texto LilyPond coloreado como en el escritorio con su pestaña deslizante (tócala para ocultar o mostrar el texto, arrástrala de lado para ensancharlo o estrecharlo; el ancho se conserva), y la
  partitura dibujada por el motor de grabado propio de Euterpes en hojas A4 con márgenes de 2 cm: pellizcar para ampliar, arrastrar para
  desplazar, Ajustar, pasar de página y un cursor que sigue la reproducción. La partitura es clara sea cual sea el
  tema del programa, como en el escritorio. Un teléfono no tiene pestaña Vista: sus vistas están
  en el menú ⋮, en *Vista*, dentro y fuera de Editar.
- **Edición, armar y aplicar, como en el escritorio** ([ADR 9](../../adr/009-read-and-edit.md)):
  un símbolo de la cinta se arma y permanece pulsado, una línea bajo la cinta indica qué está
  armado y cada toque en una nota lo aplica; el mismo símbolo otra vez, o *Detener*, lo desarma.
  Un valor de nota escribe donde pulsas en el pentagrama y cambia la duración de la nota que
  pulsas. Legato, horquillas y signos de octava requieren dos toques, el primero en la primera
  nota y el segundo en la última, igual que las repeticiones para la primera y la última nota
  de sus compases. La pestaña Escribir incluye Mover, las herramientas de compás, valores de
  nota, silencios, alteraciones y el Portapapeles (con Eliminar, una tecla en el escritorio). En
  el escritorio, los valores de nota, silencios y alteraciones están en su propia pestaña
  Notas. La pestaña Marcas contiene articulaciones, ornamentos, dinámicas, palabras, repeticiones
  y pedal; la pestaña Partitura, claves, tonalidades (*Otra tonalidad…* enumera las treinta) e
  indicaciones de compás. Una pulsación larga nombra un símbolo. Un teléfono muestra una sección de una
  pestaña cada vez, con su nombre en una fila bajo ella, y Editar se abre en los valores de nota.
- **Apuntar con una nota:** con un valor de nota armado, un toque escribe la nota en la línea o
  el espacio más cercano. Si en cambio mantienes el dedo sobre el pentagrama, la nota muestra dónde se
  escribirá, con su nombre encima del dedo, y suena en cada altura nueva; mueve el dedo para
  apuntar (la nota sube y baja a la mitad de la velocidad del dedo) y levántalo para escribirla.
  Fuera del pentagrama no se escribe nada.
- **Palabras:** *Letra* o *Acorde* se arma; un toque en una nota abre un cuadro bajo ella, como
  en el escritorio, y desarma la herramienta. En la letra, Espacio pasa a la siguiente nota
  y un guion une la sílaba con la siguiente; la tecla Listo o ✓ del teclado escribe y cierra;
  ‹ y › van hacia atrás y adelante (Mayús+Tab y Tab con un teclado conectado); ✕ cierra sin
  escribir. En un teléfono, las barras se ocultan mientras el cuadro está abierto.
- **Texto, emoji y tempo, como los pide el escritorio:** *Texto* pide las palabras sobre una
  nota, con un ☺ junto al cuadro que abre la cuadrícula de símbolos y emoji del escritorio
  (signos musicales, flechas, matemáticas, puntuación, letras con acento, emoji): un toque
  escribe uno donde está el cursor. El ☺ de la paleta abre la cuadrícula en los emoji, y el que
  se toca va sobre la nota. *Tempo* pide una palabra, elegida de Grave a Presto o escrita, y las
  negras por minuto, ambas opcionales; elegir una palabra propone su velocidad habitual.
- **Anotaciones**, en la sección *Anotaciones* de la pestaña Escribir: *Mano alzada* con la
  *Pluma* (color, grosor, opacidad), *Bloque de texto*, *Bloque LaTeX* y *Mover anotaciones*. Un
  teléfono no tiene TeX, así que dibuja él mismo un bloque LaTeX: sus fórmulas como MathML en la
  vista web del teléfono y sus palabras con los comandos de texto habituales, y lo guarda como
  una imagen del tamaño que el bloque tiene en el escritorio; lo que no puede dibujar se nombra en la
  ventana del bloque (ver [Escribir música](writing.md#anotaciones)).
- **Elegir notas:** sin ninguna herramienta armada, un toque elige una nota. Pulsa y suelta para
  añadir una nota a la selección; mantén pulsado y arrastra para trazar un rectángulo (con una
  herramienta armada, el rectángulo aplica la herramienta a cada nota interior). Solo Cortar,
  Copiar, Pegar, Borrar y Duplicar actúan sobre lo elegido, como los comandos de selección del
  escritorio: nunca se arman. La sección *Selección* de la pestaña Escribir, como las teclas del
  escritorio, elige todas las notas y sube o baja las elegidas un grado o una octava.
- **Mover:** la mano de la pestaña Escribir se arma y un dedo sobre una nota la arrastra: arriba
  o abajo para cambiar la altura (que se indica mientras la mueves), a los lados para su
  posición temporal en su propia voz, o al otro pentagrama de un piano. Una nota de la
  selección mueve toda la selección. Arrastrar en cualquier otro lugar sigue moviendo la
  página.
- **Compases:** se arma *Este pentagrama* o *Todos los pentagramas* y las líneas divisorias
  muestran signos ⊕: pulsa uno para añadir ahí un compás, pulsa un compás para elegirlo (se
  colorea; mantén pulsado para llegar hasta otro) y arrastra un compás hacia los lados sobre
  otro para moverlo. El menú *Acciones de compás* inserta, duplica, elimina, vacía o mueve los
  compases elegidos.
- Las herramientas son las del escritorio (`euterpes/core/editing/`). Deshacer y Rehacer
  permanecen arriba sea cual sea la pestaña, y deshacen también las anotaciones (dibujadas,
  escritas, movidas o eliminadas), en el orden en que se hizo cada cosa. El panel de texto
  también se puede editar: la partitura sigue los cambios cuando se pausa la escritura. Sus
  errores (sobre rojo) y advertencias (sobre ámbar) se marcan como los marca el escritorio, y el
  botón de advertencia de la barra inferior, con su número, muestra el siguiente: seleccionado en
  el texto y explicado en una ventana con su línea; *Problema siguiente* pasa al de después.
  El texto y la partitura siguen cada uno el cursor del otro, como en el escritorio: una nota
  tocada en la partitura se selecciona en el texto, y el cursor puesto en una nota del texto la
  elige en la partitura y la muestra.
- **Instrumentos**, la pestaña que sustituyó a la página Composición, como en el escritorio.
  *Instrumentos…* abre la ventana del escritorio: añade un pentagrama para uno de los
  instrumentos; elige un pentagrama para subirlo o bajarlo, cambiarle el nombre, eliminarlo o
  extraerlo como parte independiente; e indica quién lo toca, lo que comprueba su registro (una
  nota fuera de registro, pulsada en la lista, se elige y se muestra en pantalla) antes de que
  *Usar en este pentagrama* le dé el nombre, el sonido, la clave y la transposición del
  instrumento. *Títulos* edita la dedicatoria, el título, el subtítulo, el compositor y el opus
  en un solo paso de Deshacer. *Transponer* lleva las notas elegidas o toda la partitura un
  intervalo arriba o abajo, o a una tonalidad por el camino más corto.
- **Tres formas de mostrar la partitura**, como en el escritorio, en la pestaña Vista (en un
  teléfono, ⋮ ▸ *Vista*): *Páginas* (hojas del papel elegido), *Desplazamiento* (una tira larga,
  cuyas líneas ocupan el ancho de la
  vista con el zoom actual y se vuelven a disponer al ampliar o reducir) y *Seguimiento* (una línea
  interminable sin los títulos, que se desliza dejando el cursor inmóvil a un quinto del
  principio; la clave, la tonalidad y el compás permanecen a la izquierda sobre los compases que
  pasan). *Velocidad constante*, en la barra inferior, espacia las notas por tiempo para que el
  cursor se mueva a una sola velocidad en cualquiera de las tres formas. La elección se guarda. En *Páginas*, *Dos páginas* muestra las
  hojas de dos en dos, como un libro abierto, y *Horizontal*, en una tableta, pone las hojas en
  apaisado, como en el escritorio. La música que está a la vista sigue a la vista cuando cambia la
  forma de mostrarla o se gira la pantalla.
- **Editar o leer:** *Editar* (al lado de Deshacer) cambia entre editar y leer la partitura:
  fuera de Editar, un dedo mueve la música en cualquier dirección y la impulsa, dos pellizcan
  para ampliar, un doble toque amplía o vuelve al ancho de la hoja, y no se elige ni se arma
  nada. Un teléfono muestra las pestañas de la cinta solo en Editar. El *Atrás* de Android
  retrocede un paso cada vez: de otra página a Escribir; luego sale de la herramienta armada, del
  texto y de Editar, y solo entonces de la aplicación.
- **Nuevo y Guardar**, como en el escritorio: Nuevo empieza con la breve melodía del escritorio; una pieza
  incluida se abre como copia, así que su primer Guardar pide un título y la guarda como tuya
  en *Mis partituras* de la biblioteca (con sus imágenes), y los guardados siguientes escriben allí. Un
  asterisco antes del título marca los cambios sin guardar, y Nuevo o abrir una pieza preguntan antes si quieres
  guardarlos. Una partitura grabada, escaneada o importada está sin guardar desde el principio.
- **El trabajo sin guardar se conserva.** Android puede cerrar una aplicación en segundo plano, o
  volver a crear su ventana, en cualquier momento. Entretanto, una partitura con cambios sin
  guardar se conserva en el almacenamiento privado de la aplicación, fuera de las copias de
  seguridad, y vuelve con su texto, sus anotaciones y el lugar donde escribe Guardar. No se
  recuperan el historial de Deshacer, el tempo, el solo ni el bucle.
- **Exportar**, la lista del escritorio, en la que cada formato pregunta dónde con el selector de archivos de Android: PDF en el
  papel elegido con números de página, encabezado y pie de página, una imagen alta PNG, JPEG o SVG (el SVG lleva los
  glifos musicales como contornos y las imágenes dentro, así que no necesita ninguna fuente), MIDI, WAV (el
  soundfont elegido, o el sonido incorporado: el sintetizador aditivo del escritorio, llevado a
  Kotlin en `Rendering.kt`), MP3 (el mismo
  sonido, a 192 kbit/s, mediante LAME: `lameenc`, que el índice de paquetes de Chaquopy ha compilado para
  Android), MusicXML y una copia del texto LilyPond.
- **Grabar**, como el del escritorio: toca una pieza y Euterpes la escribe como una partitura
  nueva, aún sin guardar. Elige con qué tocar (las teclas en pantalla, un teclado MIDI o el
  micrófono, que oye una nota cada vez), el tempo en negras por minuto, la indicación de compás,
  el valor de nota al que redondear el ritmo y si el metrónomo marca el tiempo, con hasta cuatro
  compases de cuenta previa; pulsa *Iniciar*, toca después de la cuenta previa y luego *Detener y
  crear la partitura*. Las notas se escriben como en el escritorio, con su propia grabadora y su
  propia transcripción (`euterpes/mobile_recording.py`): acordes, las dos manos en dos
  pentagramas, ligaduras entre compases, silencios y la armadura inferida de las notas. El piano
  de la ventana se puede tocar sea cual sea la entrada, con dos octavas en un teléfono. Cada nota
  se mide contra los clics tal como los tocó el altavoz, menos el retardo de entrada que mide
  *Calibrar* en Práctica. El micrófono se analiza y nunca se graba, las notas que tocaste quedan
  solo en memoria y una toma se detiene a los veinte minutos.
- **Escanear**, al lado de Importar (en el menú ⋮ en un teléfono): la aplicación de cámara
  fotografía una página y homr lee su música en el teléfono, como el escritorio lee un escaneo,
  en un minuto o unos pocos (una barra muestra cuánto lleva, y Cancelar interrumpe la lectura). La
  partitura se abre como una nueva, aún sin guardar. Importar y *Añadir una pieza…* leen del mismo
  modo una imagen PNG o JPEG, y una foto compartida con Euterpes desde la galería también se abre
  así. También se lee un PDF, elegido o compartido: Android dibuja sus páginas y homr las lee una
  tras otra en una sola partitura, así que diez páginas tardan diez veces más; mientras tanto, la
  pantalla sigue encendida. El escritorio lee un PDF hecho con un programa de música a partir de los
  signos que contiene el archivo, más rápido y con menos errores; el teléfono lee todos los PDF
  como un escaneo. El teléfono lee de una imagen
  lo mismo que el escritorio, con los mismos lectores (homr y RapidOCR): las notas, las marcas,
  el pedal y las palabras (título, compositor, *dolce*, nombres de acordes). Nada sale del
  teléfono: la imagen se borra en cuanto se ha leído, y la propia aplicación nunca abre la
  cámara, así que no pide ningún permiso. Los modelos de homr y los del lector de texto llegan
  con la aplicación desde Google Play, en un paquete de recursos; cada escaneo los copia en
  el almacenamiento de la aplicación (unos 205 MB) y quita las copias al terminar, y su memoria
  también se devuelve.
- **Biblioteca**, como la del escritorio: un cuadro de búsqueda (título, compositor, número o
  carpeta), el árbol de carpetas, los detalles de la pieza elegida con *Abrir esta pieza*
  y sus páginas (hasta doce, tomadas de su PDF o dibujadas por el núcleo si no tiene). Una
  pulsación larga crea, cambia el nombre, mueve (*Mover a…*, en vez de arrastrar) o elimina
  categorías y piezas; eliminar una pieza borra sus archivos porque Android no tiene
  papelera. *Añadir una pieza…* lee un archivo LilyPond, MusicXML, MEI, ABC, MIDI o LaTeX,
  una grabación o (cuando la aplicación tiene sus modelos) un PDF o una imagen PNG o JPEG de una
  página, y pide sus detalles. La biblioteca vive en el almacenamiento de la aplicación: no se puede elegir su
  carpeta. Un teléfono muestra los detalles bajo el árbol y las páginas a pantalla completa
  (*Vista previa*).
- **Práctica**, como en el escritorio: elige tu parte; *Espérame* o *Mantener el tempo*; oye
  también tu parte, haz sonar las notas que tocas, cualquier octava; repite compases en bucle, empieza
  más lento y acelera; Iniciar, Detener y Reiniciar (el Reproducir de la barra hace lo mismo);
  notas evaluadas coloreadas en la partitura, las esperadas en el color de acento; el
  resultado, la última nota y *Qué practicar después*, guardados en el dispositivo.
  Se toca en el piano en pantalla, con las 88 teclas de La0 a Do8 (cinco octavas visibles en una
  tableta, dos en un teléfono, con flechas para recorrerlo), con el tempo de la barra inferior y la cuenta previa del Metrónomo. El servicio
  de práctica del escritorio la evalúa (`euterpes/services/app_practice.py`) con un reproductor
  silencioso; la aplicación hace sonar las partes que deben oírse a partir de un archivo MIDI
  sincronizado con él. La entrada puede ser las teclas en pantalla, un teclado MIDI (USB o
  Bluetooth, mediante el servicio MIDI de Android) o el micrófono, una voz; *Calibrar* mide el
  retardo de entrada pulsando al ritmo de los clics. *En la partitura* muestra como sombra las
  notas tocadas, hace palpitar la nota del cursor y dibuja las duraciones como barras; Opciones
  guarda los efectos al acertar una nota (sacudida, anillo, aura, chispas, estrellas,
  corazones, fuegos artificiales), su paleta y el aspecto del cursor (barra, punto, punto que
  rebota, emoji), como en el escritorio. *Grabar esta sesión* la guarda en el dispositivo,
  con el sonido del micrófono si es la entrada; *Grabaciones…* la reproduce sobre la partitura,
  enumera los errores, cambia el nombre, elimina y exporta su sonido como WAV o MP3. No se
  puede exportar vídeo.
- **Ritmo** y **Lectura a primera vista**, pestañas en la parte superior de la página Práctica,
  como los juegos del escritorio: unos compases nunca vistos en un nivel (de 1 a 6), con el
  número de compases, el tempo, la clave para la lectura a primera vista y *Clic en cada pulso*;
  *Escuchar* los toca después de un compás de clics, *Ritmo nuevo* o *Compases nuevos* crea
  otros, e *Iniciar* toca un compás de clics y luego evalúa cada nota a medida que llega. El
  ritmo se toca en la zona *Pulsar* (o en cualquier tecla de la entrada: la altura nunca cuenta),
  manteniendo cada nota toda su duración; en la lectura a primera vista, los compases se tocan
  una sola vez, a tiempo y a la altura escrita, en el piano en pantalla o en la entrada. Después
  vienen el resultado, el recuento de cada tipo y los colores en el pentagrama. Los compases son
  un documento aparte: la pieza abierta nunca se modifica, y las sesiones de un juego no se
  recuerdan para *Qué practicar después* ni se graban. Los textos de los juegos son los del
  escritorio, en sus traducciones.
- **Dictado**, la tercera pestaña, como el del escritorio: una melodía corta nunca oída en un
  nivel (de 1 a 6), con el número de compases, la clave y *Dar la primera nota*. *Reproducir* la
  toca después de un compás de entrada, tantas veces como quieras, y *Melodía nueva* crea otra.
  La respuesta se escribe en un pentagrama vacío, propio de la pestaña, con las herramientas del
  dictado del escritorio (valores de nota, el puntillo y la ligadura de prolongación, silencios,
  alteraciones, articulaciones y dinámicas), que se eligen y se pulsan en el pentagrama como en la
  página Escribir; las notas elegidas suben o bajan un grado o una octava, o se vuelven silencios
  con *Eliminar*. Nada suena al escribir una nota. Deshacer, Rehacer y *Borrar* actúan solo sobre
  la respuesta. *Comprobar* la puntúa en las seis partes del escritorio, con la suma sobre 100
  (pulsar una parte dice qué evalúa), y muestra la melodía bajo la respuesta, sus notas en verde
  donde la respuesta las tiene a la altura y en el momento justos y en rojo donde no; después,
  *Reproducir la tuya* toca la respuesta. Un teléfono deja las herramientas en secciones bajo la
  respuesta, y el nivel, los compases, la clave y la primera nota en *Opciones*; una tableta las
  pone en barras encima. La pieza abierta nunca se modifica.
- **Herramientas:** el Afinador y el Metrónomo en una sola página de la barra de páginas. Desliza a la izquierda
  desde el Afinador para llegar al Metrónomo, a la derecha para volver, o pulsa sus nombres en
  el título, que indica cuál se muestra. La varilla del péndulo y la rueda del afinador responden
  a los arrastres que empiezan sobre ellas.
- **Metrónomo**, como en el escritorio: arrastra la varilla del péndulo para fijar el tempo
  (silenciosa mientras se mantiene pulsada, marcando desde el lugar donde se suelta), púlsala
  para detenerlo; de 30 a 250 pulsos por minuto, pulsos por compás, acento, marcar el tempo con Pulsar y
  una cuenta previa de hasta cuatro compases antes de la partitura. Es el único metrónomo de la
  barra inferior: mientras suena la partitura marca sus pulsos (bloques de madera escritos en
  el archivo MIDI que se reproduce) y, en los demás casos, marca por sí solo.
- **Afinador**, como en el escritorio: la rueda de notas, que se gira arrastrándola, pulsando
  junto al visor o con los botones de paso, con la aguja de centésimas dentro y *Escuchar* en el
  centro; *Definir como nota objetivo*; La4 de 400 a 480 Hz; el tono de referencia, largo o
  breve (*Tono largo* o *Hacer sonar*), para las cuerdas de cada instrumento o cualquier nota; y el gráfico y resumen de la
  sesión. El detector de altura YIN (`euterpes/dsp/pitch.py`, en Kotlin en `Listening.kt`)
  escucha de 40 a 4300 Hz; el núcleo guarda la sesión. Salir del afinador detiene la escucha y el
  tono. Android solicita el micrófono la primera vez; no se guarda nada de lo escuchado.
- **El silencio general del micrófono** en la barra inferior, como en el escritorio: silenciado, no escucha nada.
- **Opciones**, en las páginas del escritorio. *General*: nombres de notas (letras, letras
  alemanas o solfeo), empezar con la última pieza (activado salvo que lo desactives), la copia de la
  partitura guardada en los archivos exportados (no en PDF) y el aviso de lo que no puede contener
  un formato, Donar, y el
  menú Ayuda del escritorio (*Documentación*, *Informar de un problema…*, ambos en el
  navegador). *Apariencia*: temas,
  acento, colores propios para texto y selección, tema de la partitura, tamaño y saltos de
  línea del editor. *Vista de la partitura*: papel, orientación, márgenes, tamaño de la partitura
  impresa y espaciado (las hojas de una tableta y el PDF; un teléfono adapta la música a su ancho), y notas coloreadas para
  leerlas. *Práctica*: modo, entrada e interruptores de la sesión, bucle lento, retardo de
  entrada, efectos y cursor. *Sonido*: silencio, silencio del micrófono, cuenta previa, altura de
  La4, soundfonts y retraso de la imagen respecto al sonido (de 0 a 500 ms, ajustado de oído
  con el metrónomo en marcha). Aquí no están el idioma, la carpeta de la biblioteca, la
  comprobación de actualizaciones, el programa LaTeX, la elección del micrófono ni la página
  Accesibilidad del escritorio.
- **Tamaño de la partitura impresa** es un porcentaje del tamaño de pentagrama que fija el archivo (`set-global-staff-size`) o, si no, del tamaño físico automático, aparte del zoom de la pantalla. Un valor mayor puede necesitar más páginas de PDF; un sistema demasiado alto para una hoja se reduce para que quepa. En un teléfono, la hoja en pantalla es más estrecha que el papel elegido para el PDF.
- **El papel del propio archivo** manda: la hoja y los márgenes de su `\paper` sustituyen a los de Opciones, en las hojas de una tableta y en el PDF.
- Los nombres de los instrumentos siguen al archivo, como los imprime LilyPond: el `instrumentName` de un pentagrama antes de la primera línea, su `shortInstrumentName` antes de las siguientes y nada cuando no lo tiene. **Repetir los nombres completos de los instrumentos cuando no hay nombre corto**, desactivado al principio, pone el nombre completo antes de cada línea de un pentagrama sin nombre corto.
- **Decoración de página**, en *Opciones ▸ Vista de la partitura* y en la pestaña Partitura de la página Escribir, se aplica a la vista de páginas y al PDF: la posición del número de página o ninguno, si se numera la primera página y el primer número. Las plantillas de encabezado y pie aceptan `{title}`, `{composer}`, `{page}` y `{pages}`; el encabezado empieza en la segunda página.
- **El viaje de Orfeo**, la aventura del escritorio, ofrecida una vez al primer inicio y
  guardada en *Opciones ▸ General* (reanudar, reiniciar). La historia, el orden de sus once
  capítulos y lo que resuelve cada uno están en el núcleo (`euterpes/core/quest.py`), compartido
  con el escritorio; la aplicación adapta cada tarea al uso táctil, destaca el control que hay
  que usar y vigila si se ha completado. En un teléfono, la tarjeta se contrae hasta quedar en la
  tarea en cuanto avanzas más allá de ella.
- **Vistas del pulso**, como en el escritorio: además del péndulo, una barra de tiempos, una bola
  que se balancea, un círculo y un polígono (Metrónomo, *Vista*); un toque en ellos inicia y detiene el metrónomo.
- **El metrónomo detrás de la partitura**, como en el escritorio: *Mostrarlo detrás de la partitura* en la página Metrónomo, con su tamaño. Se ve pálido detrás de las notas, en la vista elegida allí, mientras el metrónomo marca. El papel, el metrónomo y las notas son tres capas, así que un cuadro de su oscilación no vuelve a dibujar ninguna de las otras dos.
- **El icono** es adaptable, hecho a partir del dibujo del escritorio (`tools/lyre.svg`) por
  `tools/make_icon.py`: el lanzador lo recorta con su propia forma y los iconos con tema tiñen la lira.
- **Teléfonos** (una sola aplicación, que adopta el diseño de teléfono en una pantalla de menos de
  600 dp de ancho o de menos de 480 dp de alto, y cambia al instante cuando se gira una tableta o se despliega un teléfono):
  Escribir, Práctica, Herramientas, Biblioteca y Opciones (≡) en la parte inferior, con accesos
  directos al Afinador y al Metrónomo en la barra de controles; una barra superior delgada con
  el nombre de la página (el título de la partitura en Escribir, con Editar, Deshacer, Rehacer,
  el texto y los comandos de archivo; en Herramientas, los dos nombres entre los que cambiar);
  las pestañas de la cinta a lo largo del pie de Escribir, cada una de las cuales abre una fila con sus
  secciones (Marcas: Articulaciones, Ornamentos, Dinámicas, etc.) y, encima, los símbolos de la
  sección elegida, con la partitura todavía a la vista para pulsar notas; el texto en lugar de la partitura; y la partitura
  dibujada en papel de 100 mm de ancho, para que el pentagrama conserve un tamaño legible y la música se redistribuya según
  la pantalla. Reproducir, detener, dónde está la música, el Afinador, el Metrónomo, el tempo (su menú contiene
  el interruptor del metrónomo), el micrófono y el sonido permanecen a la vista. La Biblioteca coloca los detalles
  debajo del árbol; los controles del Metrónomo pasan a varias líneas y las tarjetas del Afinador se desplazan.
- **Un teléfono de lado** tiene las páginas a lo largo de la izquierda, el título y los controles de
  reproducción en una sola barra, y las herramientas junto a la música en vez de debajo: la cinta en
  Editar, las opciones de Práctica y de sus juegos, los controles del Metrónomo junto a su imagen,
  el tono y el gráfico del Afinador junto a su rueda, los detalles de una pieza junto al árbol de la
  biblioteca. La partitura se dispone para la pantalla ancha.

Todavía no en Android: en Práctica, elegir compases de bucle en la partitura
y exportar una grabación como vídeo; las exportaciones FLAC y Ogg Vorbis; y el tono del
afinador con un soundfont (es el sencillo).
La sombra de una nota que el escritorio muestra al pasar el ratón aparece aquí mientras se
mantiene un dedo sobre el pentagrama.

## Compilación

El proyecto Gradle está en `android/`.

- Instala el SDK de Android (API 36 y build-tools 36.0.0), el NDK 30.0.16248370, JDK 17 o
  posterior, Python 3.13, Bash y GNU make. Primero compila los wheels locales de LAME desde la raíz
  del repositorio (sustituye la ruta del NDK):
  `python android/build_lame_wheels.py --ndk "$ANDROID_HOME/ndk/30.0.16248370"`.
  En Windows usa Git Bash y GNU make, e indica las rutas de sus ejecutables con `--bash`, `--shell`
  y `--make` si no están en el PATH. La ruta del shell debe tener una ruta corta sin espacios.
  Después abre `android/` en Android Studio o ejecuta allí `gradlew assembleDebug`.
- La versión de la aplicación es la del programa, leída de `euterpes/__init__.py`.
- Chaquopy instala `lameenc` y la biblioteca LAME recompilada solo desde `android/build/lame-wheels`;
  no puede volver sin avisar a la antigua biblioteca alineada a 4 KB del índice de paquetes. El generador
  de wheels comprueba los hashes fijados del código fuente y del wheel original, usa el NDK para enlazar LAME con
  alineación de 16 KB y quita el antiguo ejecutable de línea de comandos, que no se usa. Estos wheels son de uso
  exclusivo de esta aplicación: la biblioteca recompilada apunta a la API 26 aunque la etiqueta heredada de su wheel diga API 21;
  la compilación de Gradle exige la API 26 o superior. El generador necesita acceso a la red para sus entradas fijadas.
  Chaquopy necesita Python 3.13 en el ordenador, igual que la aplicación. Si el `python` predeterminado
  es otro, establece `euterpes.buildPython=<path to a python>` en `android/local.properties`.
- Los wheels del escaneo con la cámara (numpy y Pillow, con las bibliotecas que enlazan) vienen
  del índice de paquetes de Chaquopy, fijados por hash y comprobados para la alineación de 16 KB:
  `python android/fetch_wheels.py`, una vez, antes de la primera compilación.
- Los seis modelos de homr y los tres del lector de texto van en un paquete de recursos de
  instalación (`android/models`), que Google Play instala con la app: `python tools/fetch_engines.py`
  los pone en `engines/homr`, y la compilación los enlaza en el paquete (enlaces duros, o
  copias donde el disco no los admite). Un APK no lleva paquetes de recursos, así que un APK de
  `assembleDebug` tiene los modelos entre sus propios recursos, y Escanear funciona en cualquier
  dispositivo o emulador donde se instale.
- Otros ajustes de `android/local.properties`: `euterpes.buildRoot=<folder>` compila cada módulo
  allí (`<folder>/app`) en lugar de en el repositorio, para un disco con más espacio;
  `euterpes.x86=true` añade x86_64 para el emulador, y `euterpes.x86=only` compila solo x86_64,
  un APK para el emulador de la mitad de tamaño. Ninguna versión publicada lleva x86_64.
- El código fuente de la biblioteca LAME 3.100 tiene licencia LGPL versión 2 o posterior; el wheel `lameenc` 1.7.0 declara
  la LGPL versión 3. Sus archivos de licencia se conservan en las dependencias empaquetadas. El generador usa el
  [archivo de código fuente de LAME](https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz) sin modificar
  y el [wheel del codificador de Chaquopy](https://chaquo.com/pypi-13.1/lameenc/), basado en
  [lameenc 1.7.0](https://github.com/chrisstaite/lameenc/tree/v1.7.0) con
  [el parche de compilación de Chaquopy](https://github.com/chaquo/chaquopy/blob/0438424bfc4cb582e4b214bbabfcd4bdf1152bb5/server/pypi/packages/lameenc/patches/chaquopy.patch).
  El wheel de la interfaz incluye el texto de la LGPLv3, pero no el de la GPLv3 que esta incorpora.
  Quien distribuya la aplicación debe valorar los textos GPL/LGPL aplicables y los requisitos de código fuente, avisos,
  sustitución e instalación; conservar solo los archivos de licencia del wheel no garantiza
  el cumplimiento.
- El código fuente, los hashes de los wheels de entrada, la revisión del NDK y las opciones de compilación están fijados. Las marcas de
  tiempo del archivo del wheel recompilado son fijas; no se garantizan bytes idénticos en distintos equipos o
  cadenas de herramientas.
- Después de compilar, ejecuta `python android/verify_16k.py android/app/build/outputs/apk/debug/app-debug.apk`
  (bajo la raíz de compilación, si se ha fijado una) y el mismo comando con `android/app/build/outputs/bundle/release/app-release.aab` después de
  `bundleRelease`. Comprueban los segmentos de carga ELF, incluidos los archivos anidados de Chaquopy, no la
  alineación ZIP. Comprueba el APK aparte con `zipalign -c -P 16 4 <apk>` del SDK. Un bundle de publicación
  también necesita firma, la comprobación de alineación de los APK que genera Play y pruebas en un dispositivo o
  emulador Android con páginas de 16 KB antes de publicarlo.
- La compilación copia en la aplicación el paquete `euterpes` del repositorio, sin `ui/`, los adaptadores
  del escritorio ni la línea de comandos, y la fuente Bravura y el icono como recursos de Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` la instala en un dispositivo o
  emulador. Para probar el diseño de tableta en un emulador de teléfono: `adb shell wm size 2560x1600` y
  `adb shell wm density 320` (se deshace con `wm size reset` y `wm density reset`, lo que
  devuelve el diseño de teléfono mientras la aplicación se ejecuta).
- Las compilaciones de depuración llevan una autocomprobación (`app/src/debug`), que nunca va en
  una versión publicada. Se ejecuta sobre archivos puestos en la carpeta de la aplicación con
  `adb exec-in run-as io.github.dutrairs.euterpes sh -c 'cat > files/NAME' < FILE`, y se inicia
  con `adb shell am start -n io.github.dutrairs.euterpes/.SelfCheckActivity`; el informe está en
  `adb logcat -s EuterpesCheck` y en `files/selfcheck.txt`.
  - `cv2_cases.json`, creado con `python android/make_cv2_cases.py cv2_cases.json`: las llamadas
    a OpenCV que hace homr, ejecutadas de nuevo con el `cv2` de la aplicación
    (`app/src/main/python/cv2`) y comparadas con el OpenCV del escritorio.
  - `scan.png` con los seis modelos en `files/models/` (o la copia que hizo el primer escaneo de
    la aplicación): la página leída como la aplicación lee una fotografía; el resultado se
    escribe en `files/scan-read.json`, y el informe da la memoria de la aplicación antes y
    después de la página y cualquier sesión de un modelo que siga cargada.
  - `bench/<piece>/page<n>.png`, las páginas de una pieza del conjunto de prueba de precisión,
    con los modelos: las páginas de cada carpeta se leen en una sola ejecución; su
    `read.musicxml` se deja junto a ellas, para evaluarlo en el ordenador con `tools/accuracy`,
    y el informe da el tiempo y la memoria antes, en su punto máximo y después. Da a cada página
    su propia carpeta: la aplicación lee una página cada vez, y dos páginas en una sola ejecución
    superaron la memoria de un emulador de 2,5 GB.

## Dónde está el código

| Pieza | Ubicación |
|---|---|
| La fachada que llama Kotlin (biblioteca, grabado, MIDI, metrónomo y afinador) | `euterpes/mobile.py` |
| El diseño de página compartido con la vista de página del escritorio | `euterpes/core/engraving/pages.py` |
| Rutas Android (`IS_ANDROID`, la carpeta privada de la aplicación) | `euterpes/paths.py` |
| La ventana: barra de páginas, barra inferior, Opciones; qué diseño | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| La ventana de un teléfono: barra superior, páginas en la parte inferior, controles | `Phone.kt` |
| Páginas | `WritePage.kt`, `LibraryPage.kt`, `ToolsPage.kt` |
| Las ventanas de la partitura: Instrumentos, Títulos, Transponer | `ScoreDialogs.kt` |
| Biblioteca | `LibraryDialogs.kt`, `LibraryPreview.kt` |
| Práctica | `PracticePage.kt`, `Practice.kt`, `Piano.kt`, `MidiKeys.kt`; `euterpes/services/app_practice.py` |
| Ritmo y Lectura a primera vista | `GamesPage.kt`, `Games.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Dictado | `DictationPage.kt`, `Dictation.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Grabar | `Recorder.kt`, `RecordDialog.kt`; `euterpes/mobile_recording.py` |
| Escanear: los modelos, la ventana de espera; homr en el proceso de la aplicación; su `cv2` y su `onnxruntime` | `Scan.kt`; `euterpes/mobile_scan.py`; `android/app/src/main/python/`; el paquete de los modelos en `android/models/` |
| Herramientas | `MetronomePage.kt`, `BeatViews.kt`; `TunerPage.kt`, `TunerDial.kt`, `TunerChart.kt` |
| El dibujo de la partitura y el cursor | `ScoreView.kt`, `Engraving.kt` |
| Estado y llamadas a Python | `AppState.kt`, `Python.kt` |
| Sonido: reproducción, clics, el tono | `Player.kt`, `Sound.kt` |
| Soundfonts: los archivos, las descargas, el sonido generado | `SoundFonts.kt`, `euterpes/mobile_sound.py` |
| Escucha: el micrófono y el detector de altura YIN | `Listening.kt` (pruebas en `app/src/test/`) |
| Exportar: dibujo PDF y PNG, contornos de glifos para SVG; generación de WAV | `Exports.kt`, `Rendering.kt` |
| El escritor SVG (núcleo compartido) | `euterpes/core/engraving/svg.py` |
| La aventura: historia y reglas; sus palabras para pantallas táctiles; su tarjeta | `euterpes/core/quest.py`; `mobile.py`; `Quest.kt`, `QuestCard.kt` |
| Colores y widgets copiados desde el escritorio | `Theme.kt`, `Widgets.kt` |
| Pruebas de la fachada | `tests/test_mobile*.py` |
