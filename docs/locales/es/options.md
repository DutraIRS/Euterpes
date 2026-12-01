# Opciones

**Opciones** (el engranaje en la parte inferior del riel, *Ayuda ▸ Opciones…* o **Ctrl+,**) tiene todas las preferencias de Euterpes. Un cambio entra en vigor de inmediato y se mantiene; **Cerrar** solo cierra la ventana. Las opciones que también encuentras en otros lugares, como los interruptores de práctica en el panel de práctica o el modo de página en la pestaña Ver, tienen la misma configuración: cámbiala en cualquier lugar y el otro sigue.

## General

- **Tema** del programa: sigue Windows, claro, oscuro, sepia, medianoche, negro o alto contraste. **Negro** es el tema oscuro en negro verdadero: en una pantalla OLED los píxeles negros están apagados, lo que ahorra energía y parece más profundo en una habitación oscura.
- **Color de acento**, **Color de texto**, **Color de enlace** y **Color de selección**: tus propios colores sobre el tema elegido. El color del enlace es para enlaces, como los de las tarjetas del tutorial; el color de selección es para el texto seleccionado y para las notas seleccionadas en la partitura. A menos que los elijas, los enlaces y la selección toman el color de acento. Haga clic en la muestra para elegir un color; el programa cambia de una vez y lo mantiene, también cuando cambias de tema. **Utilice el color del tema** para devolverle el color al tema. El texto en el acento y en la selección se vuelve blanco o negro, lo que se lea mejor.
- **Idioma** de la interfaz. Se utiliza desde el siguiente inicio.
- **Nombres de notas**: **Letras** (C D E F G A B) o **Solfège** (Do Re Mi Fa Sol La Si, con Do siempre C). Cambia los nombres que muestra el programa, como la nota que arrastras, las teclas en la ventana de Transposición, el afinador y las listas de notas fuera de rango, de una vez. El propio texto de la partitura conserva los nombres de las notas de LilyPond.
- **Biblioteca**: donde se guardan tus piezas. **Cambiar…** lo mueve a otra carpeta (ver [La biblioteca](library.md)).
- **Tamaño del texto del editor** y si las líneas largas **se rompen en el borde de la ventana**.
- **Buscar actualizaciones al inicio**: el único momento en que Euterpes usa la red (consulte [Privacidad](privacy.md)).
- **Guarde una copia de la partitura dentro de los archivos exportados**, al principio: un archivo PDF, imagen, MIDI, MusicXML o audio luego se abre aquí nuevamente sin perder nada ([Importar y exportar](import-export.md#a-copy-of-the-score-in-every-file)). Cualquier persona a la que le envíe el archivo también recibirá la copia.
- **Diga lo que un formato no puede contener antes de exportarlo**, al principio ([Qué contiene cada formato](import-export.md#what-each-format-holds)).

## Vista de puntuación

- **Tema de la partitura**: los colores del papel y la tinta de la partitura, además de la temática del programa.
- **Papel**, de lado o no, o un tamaño **personalizado**; **márgenes de página**; el **espacio entre líneas de música**, **entre pentagramas**, **entre título y subtítulo** y **arriba del compositor**. A ellos les siguen la vista de página y una exportación PDF.
- **Muestra la partitura** como un desplazamiento largo, páginas una a la vez o una línea con la música pasando el cursor.
- **Espaciar las notas por tiempo**, para que el cursor se mueva a una velocidad.
- **Colorea las notas para leerlas**: *Color sostenidos y bemoles* pinta cada nota alterada (su cabecera, signo, raíz, bandera, puntos y su propio tramo de viga) en el color de los sostenidos o bemoles; *Colorea cada nota por su nombre* pinta cada C, D, etc. con un color propio. Una nota en un acorde mantiene su color a menos que todas las notas del acorde lo compartan. Cada color se puede cambiar con una muestra.

## Práctica

- **Modo de práctica**: *Espérame* (la partitura espera cada nota correcta) o *Mantener el tempo*.
- **Juega con**: las teclas en pantalla y de la computadora, el micrófono o un teclado MIDI elegido en el panel de práctica.
- **Escucha mi parte interpretada también**, **suena las notas que toco**, **acepta una nota correcta en cualquier octava**.
- Lo que muestra la partitura mientras tocas: las notas que tocas como **sombras**, la nota en el cursor **palpitante**, **cuánto tiempo se mantuvo presionada cada nota**.
- **Un bucle comienza más lento, luego se acelera**: dónde comienza un bucle lento y cuánto más rápido es cada paso. Los compases del bucle pertenecen a la pieza y se eligen en el panel de práctica.
- **Timing**: el **retardo de entrada** y el **péndulo** que oscila con los clics.
- **La nota que tocas**: su cabeza **palpita**; o la **nota entera crece y tiembla**, luego vuelve a la normalidad.
- **Explosiones de cada nota que tocas**: un halo en expansión, un aura brillante, chispas voladoras, estrellas titilantes, corazones flotantes. **Los fuegos artificiales** tienen su propio grupo.
- **Colores de efectos**: el halo y el brillo siempre toman el color de cómo salió la nota; las chispas, las estrellas, los corazones y los fuegos artificiales toman la **paleta** que elijas: arcoíris (cada color, pasando de una nota a otra), cálido, frío, pastel, dorado o **mis tres colores**, que eliges con muestras. Cada elección se aplica a la vez.
- **El cursor**: su estilo (una barra, un punto, un punto que rebota, un emoji o un emoji que rebota), su emoji y su tamaño.

## Sonido

- **Silencia todo el programa**, y **mantén el micrófono cerrado** lo que te pida. Los dos botones a la derecha de la barra inferior hacen lo mismo.
- **Cuenta antes de reproducir**, en compases: 0 inicia la música a la vez.
- **Tono de A4 para el afinador**, de 400 a 480 Hz.
- **Imagen detrás del sonido**: cuánto tiempo duran el cursor, los péndulos y las otras vistas del
  beat espere a que se escuche el sonido. Una tarjeta de sonido reproduce sonido un poco después de ser entregada.
  encima, por lo que sin él el cursor pasa una nota, o el péndulo llega a su lado, justo antes
  lo oyes. **Automático** espera el tiempo que la tarjeta de sonido indique; si el sonido aun
  parece tarde, súbelo (hasta 500 ms) mientras suena la música o el metrónomo hasta que se encuentren.
  No cambia nada en cuándo suenan las notas o cómo se juzga tu interpretación en la práctica.
- **Soundfonts** para la música y el tono del sintonizador (ver [Tu propio soundfonts](soundfonts.md)), y dónde está LilyPond (ver [Grabado LilyPond](lilypond.md)).

## Se mantienen donde los usas

Algunas opciones son recordadas por la página que las usa y no se repiten en Opciones: el tamaño y el lugar de la ventana, los archivos recientes, el zoom, el texto al lado de la partitura y su ancho, la cinta doblada, los compases de un bucle, el tempo y los tiempos de la página del Metrónomo, el instrumento, la nota y la comparación de la página del Afinador, y el progreso de la aventura.
