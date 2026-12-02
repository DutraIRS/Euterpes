# Opciones

**Opciones** (el engranaje en la parte inferior del riel, *Ayuda ▸ Opciones…* o **Ctrl+,**) tiene todas las preferencias de Euterpes. Un cambio entra en vigor de inmediato y se mantiene; **Cerrar** solo cierra la ventana. Las opciones que también encuentras en otros lugares, como los interruptores de práctica en el panel de práctica o el modo de página en la pestaña Ver, tienen la misma configuración: cámbiala en cualquier lugar y el otro sigue.

## General

- **Tema** del programa: sigue Windows, claro, oscuro, sepia, medianoche, negro o alto contraste. **Negro** es el tema oscuro en negro verdadero: en una pantalla OLED los píxeles negros están apagados, lo que ahorra energía y parece más profundo en una habitación oscura.
- **Color de acento**, **Color de texto**, **Color de enlace** y **Color de selección**: tus propios colores sobre el tema elegido. El color del enlace es para enlaces, como los de las tarjetas del tutorial; el color de selección es para el texto seleccionado y para las notas seleccionadas en la partitura. A menos que los elijas, los enlaces y la selección toman el color de acento. Haga clic en la muestra para elegir un color; el programa cambia de una vez y lo mantiene, también cuando cambias de tema. **Utilice el color del tema** para devolverle el color al tema. El texto en el acento y en la selección se vuelve blanco o negro, lo que se lea mejor.
- **Idioma** de la interfaz. Se utiliza desde el siguiente inicio.
- **Nombres de notas**: **Letras** (C D E F G A B) o **Solfeo** (Do Re Mi Fa Sol La Si, con Do siempre C). Cambia de inmediato los nombres mostrados por el programa, como la nota arrastrada, las teclas de la ventana Transponer, el afinador y las listas de notas fuera del registro. El texto conserva los nombres de notas de LilyPond.
- **Biblioteca**: donde se guardan tus piezas. **Cambiar…** lo mueve a otra carpeta (ver [La biblioteca](library.md)).
- **Tamaño del texto del editor** y si las líneas largas **se rompen en el borde de la ventana**.
- **Buscar actualizaciones al inicio**: el único momento en que Euterpes usa la red (consulte [Privacidad](privacy.md)).
- **Guardar una copia de la partitura dentro de los archivos exportados**: un PDF, imagen, archivo MIDI, MusicXML o audio podrá volver a abrirse aquí sin perder nada ([Importar y exportar](import-export.md#una-copia-de-la-partitura-en-cada-archivo)). Quien reciba el archivo también recibirá la copia.
- **Indicar qué no puede contener un formato antes de exportarlo** ([Qué contiene cada formato](import-export.md#qué-contiene-cada-formato)).

## Vista de la partitura

- **Tema de la partitura**: los colores del papel y la tinta de la partitura, además de la temática del programa.
- **Papel**, horizontal o vertical, o de tamaño **personalizado**; **márgenes de página**; espacio **entre líneas de música**, **entre pentagramas**, **entre título y subtítulo** y **sobre el compositor**. La vista de página y la exportación PDF usan estos ajustes.
- **Tamaño de la partitura impresa** cambia el tamaño físico de la música en el papel y en el PDF, sin depender del zoom de la pantalla. 100 % es el tamaño automático; un porcentaje mayor puede necesitar más páginas. Un sistema demasiado alto para la hoja elegida se reduce para que quepa.
- **Números de página, encabezado y pie**: dónde va el número de página (arriba a la derecha, arriba o abajo en el centro, abajo a la derecha, o ninguno), el número de la primera página y si esta lleva uno, un **encabezado** para las páginas después de la primera y un **pie** para todas. En ellos, `{title}`, `{composer}` y `{page}` representan el título, el compositor y el número de la página.
- **Abreviar los nombres de los instrumentos después de la primera página**, desactivado al principio: usa el `shortInstrumentName` entre comillas del bloque `\with` de un pentagrama o un `\set Staff.shortInstrumentName` inicial en las páginas siguientes, en la vista de páginas y en el PDF. Todos los sistemas de la primera página conservan el `instrumentName` completo, y un pentagrama sin nombre corto conserva el suyo.
- **Muestra la partitura** como un desplazamiento largo, páginas una a la vez o una línea con la música pasando el cursor.
- **Espaciar las notas por tiempo**, para que el cursor se mueva a una velocidad.
- **Colorea las notas para leerlas**: *Color sostenidos y bemoles* pinta cada nota alterada (su cabecera, signo, raíz, bandera, puntos y su propio tramo de viga) en el color de los sostenidos o bemoles; *Colorea cada nota por su nombre* pinta cada C, D, etc. con un color propio. Una nota en un acorde mantiene su color a menos que todas las notas del acorde lo compartan. Cada color se puede cambiar con una muestra.

## Práctica

- **Modo de práctica**: *Espérame* (la partitura espera cada nota correcta) o *Mantener el tempo*.
- **Tocas con**: las teclas en pantalla y del ordenador, el micrófono o un teclado MIDI elegido en el panel de práctica.
- **Escucha mi parte interpretada también**, **suena las notas que toco**, **acepta una nota correcta en cualquier octava**.
- Lo que muestra la partitura mientras tocas: las notas que tocas como **sombras**, la nota en el cursor **palpitante**, **cuánto tiempo se mantuvo presionada cada nota**.
- **Un bucle comienza más lento, luego se acelera**: dónde comienza un bucle lento y cuánto más rápido es cada paso. Los compases del bucle pertenecen a la pieza y se eligen en el panel de práctica.
- **Sincronización**: el **retardo de entrada** y el **péndulo** que oscila con los clics.
- **La nota que tocas**: su cabeza **palpita**; o la **nota entera crece y tiembla**, luego vuelve a la normalidad.
- **Explosiones de cada nota que tocas**: un halo en expansión, un aura brillante, chispas voladoras, estrellas titilantes, corazones flotantes. **Los fuegos artificiales** tienen su propio grupo.
- **Colores de efectos**: el halo y el brillo siempre toman el color de cómo salió la nota; las chispas, las estrellas, los corazones y los fuegos artificiales toman la **paleta** que elijas: arcoíris (cada color, pasando de una nota a otra), cálido, frío, pastel, dorado o **mis tres colores**, que eliges con muestras. Cada elección se aplica a la vez.
- **El cursor**: su estilo (una barra, un punto, un punto que rebota, un emoji o un emoji que rebota), su emoji y su tamaño.

## Sonido

- **Silencia todo el programa**, y **mantén el micrófono cerrado** lo que te pida. Los dos botones a la derecha de la barra inferior hacen lo mismo.
- **Cuenta antes de reproducir**, en compases: 0 inicia la música a la vez.
- **Tono de A4 para el afinador**, de 400 a 480 Hz.
- **Imagen detrás del sonido**: cuánto tiempo duran el cursor, los péndulos y las otras vistas del
  ritmo espera a que se oiga el sonido. La tarjeta de sonido reproduce con un pequeño retraso tras recibir la señal:
  sin este ajuste, el cursor pasa una nota o el péndulo llega a un extremo justo antes de que la oigas.
  **Automático** usa el tiempo que indica la tarjeta; si el sonido aún parece tardío, auméntalo
  (hasta 500 ms) mientras suena la música o el metrónomo, hasta que ambas señales coincidan.
  No cambia cuándo suenan las notas ni cómo se evalúa tu interpretación.
- **Fuentes de sonido** para la música y el tono del afinador (consulta [Tus propias fuentes de sonido](soundfonts.md)) y la ubicación de LilyPond (consulta [Grabado con LilyPond](lilypond.md)).

## Se mantienen donde los usas

Algunas opciones son recordadas por la página que las usa y no se repiten en Opciones: el tamaño y el lugar de la ventana, los archivos recientes, el zoom, el texto al lado de la partitura y su ancho, la cinta doblada, los compases de un bucle, el tempo y los tiempos de la página del Metrónomo, el instrumento, la nota y la comparación de la página del Afinador, y el progreso de la aventura.
