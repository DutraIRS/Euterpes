# Opciones

**Opciones** (el engranaje al pie de la barra de la izquierda, *Ayuda ▸ Opciones…* o **Ctrl+,**) reúne todas las preferencias de Euterpes. Como en las ventanas de configuración del propio Windows, un cambio espera hasta que pulses **Aplicar** (atenuado hasta que algo cambie) o **Aceptar**, que aplica y cierra; **Cancelar**, Esc o el botón de cierre de la ventana olvidan lo que no se aplicó. Así, al ir cambiando un número, como el tamaño de la partitura impresa, una partitura grande se vuelve a maquetar una sola vez. Los botones que actúan sobre archivos en el momento, como añadir, descargar o eliminar un soundfont o elegir la carpeta de la biblioteca, siguen surtiendo efecto de inmediato. Las opciones que también encuentras en otros sitios, como los interruptores de práctica del panel de práctica o el modo de página de la pestaña Vista, son el mismo ajuste: cámbialo en un sitio y el otro lo sigue.

## General

- **Idioma** de la interfaz. Se aplica desde el próximo inicio.
- **Nombres de las notas**: **Letras** (C D E F G A B), **Letras alemanas** (C D E F G A H, con B para B♭) o **Solfeo** (Do Re Mi Fa Sol La Si, con Do siempre igual a C). Cambia los nombres que muestra el programa, como la nota que arrastras, las teclas de la ventana Transponer, el afinador (también su La4) y las listas de notas fuera de registro. El texto propio de la partitura conserva los nombres de notas de LilyPond.
- **Biblioteca**: dónde se guardan tus piezas. **Cambiar…** la traslada a otra carpeta (consulta [La biblioteca](library.md)).
- **Empezar con la pieza abierta la última vez**, desactivado al principio; si no, el programa se abre con el *Epitafio de Seikilos*.
- **Buscar actualizaciones al iniciar**: la única solicitud que Euterpes hace por su cuenta (consulta [Privacidad](privacy.md)).
- **Guardar una copia de la partitura dentro de los archivos exportados**, activada al principio: un PDF, una imagen, un MIDI, un MusicXML o un archivo de audio se vuelve a abrir aquí sin perder nada ([Importar y exportar](import-export.md#una-copia-de-la-partitura-en-cada-archivo)). Quien reciba el archivo también recibe la copia.
- **Avisar de lo que un formato no guarda antes de exportar a él**, activada al principio ([Qué contiene cada formato](import-export.md#qué-contiene-cada-formato)).
- **Programa LaTeX (opcional)**: el programa que compone los bloques de texto LaTeX (pdflatex, xelatex o tectonic), cuando Euterpes no lo encuentra por sí solo.

## Apariencia

- **Tema** del programa: seguir Windows (en Linux, seguir el sistema), claro, oscuro, sepia, medianoche, negro o alto contraste. **Negro** es el tema oscuro sobre negro puro: en una pantalla OLED los píxeles negros se apagan, lo que ahorra energía y se ve más profundo en una habitación oscura.
- **Color de acento**, **Color del texto**, **Color de los enlaces** y **Color de la selección**: tus propios colores sobre el tema elegido. El color de los enlaces es para enlaces, como los de las tarjetas del tutorial; el color de la selección es para el texto seleccionado y para las notas seleccionadas en la partitura. Si no los eliges, los enlaces y la selección toman el color de acento. Pulsa la muestra para elegir un color; el programa lo adopta al Aplicar y lo conserva, también cuando cambias de tema. **Usar el color del tema** devuelve el del propio tema. El texto sobre el acento y sobre la selección se vuelve negro o blanco, lo que se lea mejor.
- **Tema de la partitura**: los colores del papel y la tinta de la partitura, independientes del tema del programa.
- **Tamaño del texto del editor**, y si las líneas largas **se parten en el borde de la ventana**.

## Accesibilidad

- **Tamaño del programa**, del 100 % al 200 % en pasos del 10 %: todo el programa, con sus ventanas y sus textos, dibujado más grande o más pequeño. Se usa desde el próximo inicio, como el idioma, y el programa ofrece reiniciarse cuando eliges uno. Un tamaño fijado con `QT_SCALE_FACTOR` en el entorno tiene prioridad sobre esta elección, así que no pregunta nada mientras haya uno fijado.
- **Movimiento tranquilo**, un solo interruptor que detiene todo movimiento que el programa hace por su cuenta: la nota del cursor deja de palpitar, el acorde que la música espera en la práctica mantiene su tamaño en lugar de respirar, las notas que aciertas ni se sacuden ni estallan (sin anillo, resplandor, chispas, estrellas, corazones ni fuegos artificiales), un cursor que rebota queda como un punto o un emoji, y el contorno del foco del tutorial se mantiene quieto en lugar de pulsar. No se toca nada de lo que hace la música misma: el cursor sigue a la música y el péndulo del metrónomo tiene su propio interruptor.
- **Colores del resultado**: cómo la práctica indica cómo fue una nota, en la partitura y en los recuentos del panel. Los colores propios del tema dicen verde para a tiempo, ámbar para adelantada o atrasada, rojo para incorrecta y morado para omitida. El otro juego, para ojos que no distinguen el rojo del verde, dice **azul** para a tiempo, **amarillo u ocre** para adelantada o atrasada y **naranja** para incorrecta; uno para temas claros y otro para oscuros. Una nota omitida conserva su color en ambos.
- **Bajo el ratón: nombrar la nota sobre la que descansa el ratón**, activado al principio: en Editar, una pequeña etiqueta indica el nombre de la nota, su compás y su tiempo.

Los temas están en la página Apariencia, y los colores de las notas, para leerlas, en la página Vista de la partitura. El control sobre el que actúa el teclado se muestra siempre: botones, casillas, filas de lista y pestañas llevan un anillo cuando tienen el foco, y los campos de texto conservan su subrayado.

## Vista de la partitura

- **Papel**, horizontal o vertical, o de tamaño **personalizado**; **márgenes de página**; espacio **entre líneas de música**, **entre pentagramas**, **entre título y subtítulo** y **sobre el compositor**. La vista de página y la exportación PDF usan estos ajustes. Cuando el archivo fija su propio espacio entre líneas o pentagramas, o su propia hoja y márgenes en `\paper`, se usan los suyos, en pantalla igual que en el PDF.
- **Tamaño de la partitura impresa** cambia el tamaño físico de la música en el papel y en el PDF, sin depender del zoom de la pantalla. 100 % es el tamaño que fija el archivo con `set-global-staff-size` o, si no, el automático; un porcentaje mayor puede necesitar más páginas. Un sistema demasiado alto para la hoja elegida se reduce para que quepa.
- **Números de página, encabezado y pie**: dónde va el número de página (arriba a la derecha, arriba o abajo en el centro, abajo a la derecha, o ninguno), el número de la primera página y si esta lleva uno, un **encabezado** para las páginas después de la primera y un **pie** para todas. En ellos, `{title}`, `{composer}` y `{page}` representan el título, el compositor y el número de la página. Lo que el archivo fija por sí mismo manda: `first-page-number` y `print-first-page-number`, el lugar donde el markup de su encabezado o pie pone el número de página (ninguno, si redefine los encabezados sin él) y las líneas de su `oddFooterMarkup`, que sustituyen al pie escrito aquí.
- Los nombres de los instrumentos siguen al archivo, como los imprime LilyPond: el `instrumentName` de un pentagrama va antes de la primera línea, su `shortInstrumentName` (de su bloque `\with` o de un `\set Staff.shortInstrumentName` inicial) antes de las siguientes, y nada cuando no lo tiene. La primera línea empieza a la distancia `indent` del bloque `\paper` del archivo desde el margen, y las demás a `short-indent`, cuando el archivo las fija; si no, cada línea se sangra lo que necesiten sus propios nombres. **Repetir los nombres completos de los instrumentos cuando no hay nombre corto**, desactivado al principio, pone el nombre completo antes de cada línea de un pentagrama sin nombre corto.
- **Mostrar la partitura** como un desplazamiento continuo, páginas una cada vez o una línea con la música pasando ante el cursor.
- **Espaciar las notas por el tiempo**, para que el cursor avance a una sola velocidad.
- **Colorear las notas para leerlas**: *Colorear sostenidos y bemoles* pinta cada nota alterada (su cabeza, su alteración, su plica, su corchete, sus puntillos y su propio tramo de barra) con el color de los sostenidos o de los bemoles; *Colorear cada nota por su nombre* pinta todos los Do, Re, etc. con un color propio. En un acorde, una nota limita su color a su propia cabeza, a menos que todas las notas del acorde lo compartan. Cada color se puede cambiar con una muestra.

## Práctica

- **Modo de práctica**: *Espérame* (la partitura espera cada nota correcta) o *Mantener el tempo*.
- **Tocar con**: las teclas en pantalla y del ordenador, el micrófono o un teclado MIDI elegido en el panel de práctica.
- **Oír también mi parte interpretada**, **hacer sonar las notas que toco**, **aceptar una nota correcta en cualquier octava**, **grabar cada sesión de práctica, para volver a verla**.
- Lo que muestra la partitura mientras tocas: las notas que tocaste como **sombras**, la nota del cursor **palpitando**, **cuánto se mantuvo cada nota**.
- **El bucle empieza más despacio y luego acelera**: dónde empieza un bucle lento y cuánto más rápida es cada pasada. Los compases del bucle pertenecen a la pieza y se eligen en el panel de práctica.
- **Sincronía**: el **retardo de entrada** y el **péndulo** que oscila con los clics, y el **metrónomo detrás de la partitura** con su tamaño.
- **La nota acertada**: su cabeza **palpita**; o **toda la nota crece y se agita** y luego vuelve a la normalidad.
- **Ráfagas desde cada nota acertada**: un anillo que se expande, un aura brillante, chispas volando, estrellas titilantes, corazones flotantes. **Los fuegos artificiales** tienen su propio grupo.
- **Colores de los efectos**: el anillo y el resplandor siempre toman el color de cómo fue la nota; las chispas, las estrellas, los corazones y los fuegos artificiales toman la **paleta** que elijas: arcoíris (todos los colores, cambiando de nota en nota), cálidos, fríos, pastel, dorado o **mis tres colores**, que eliges con muestras.
- **El cursor**: su estilo (una barra, un punto, un punto que rebota, un emoji o un emoji que rebota), su emoji y su tamaño.

## Sonido

- **Silenciar todo el programa**, y **mantener el micrófono cerrado** lo pida quien lo pida. Los dos botones de la derecha de la barra inferior hacen lo mismo.
- **Micrófono**: el que escucha, o *Igual que el sistema*. Un micrófono que se conecta más tarde aparece en la lista cuando el programa vuelve a iniciarse.
- **Cuenta previa antes de tocar**, en compases: 0 hace empezar la música de inmediato.
- **Altura del La4 para el afinador**, de 400 a 480 Hz.
- **Retrasar el cursor para que siga al sonido**: cuánto esperan el cursor, los péndulos y las demás vistas del
  tiempo a que se oiga el sonido. Una tarjeta de sonido reproduce el sonido un poco después de recibirlo,
  así que sin este ajuste el cursor pasa una nota, o el péndulo llega a su extremo, justo antes de que la oigas.
  **Automático** espera lo que la tarjeta de sonido indique; si el sonido aún parece llegar tarde, súbelo
  (hasta 500 ms) mientras suena la música o el metrónomo, hasta que coincidan.
  No cambia en nada cuándo suenan las notas ni cómo se evalúa lo que tocas al practicar.
- **Soundfonts** para la música y el tono del afinador (consulta [Tus propios soundfonts](soundfonts.md)), y dónde está LilyPond (consulta [Grabado LilyPond](lilypond.md)).

## Se guardan donde los usas

Algunas elecciones las recuerda la página que las usa y no se repiten en Opciones: el tamaño y la posición de la ventana, los archivos recientes, el zoom, el texto junto a la partitura y su ancho, la cinta recogida, si las opciones de Configuración en la pestaña Práctica están a la vista o recogidas, los compases de un bucle, las elecciones de cada ejercicio de la página Práctica, el tempo y los tiempos de la página del Metrónomo, el instrumento, la nota y la comparación de la página del Afinador, y el progreso de la aventura.
