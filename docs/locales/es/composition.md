# Composición: instrumentos, rangos y partes.

El grupo **Instrumentos** de la pestaña **Partitura** añade instrumentos, comprueba si cada pentagrama se ajusta al registro de su instrumento y guarda un pentagrama como parte independiente. Cada cambio se realiza en el texto, por lo que **Ctrl+Z** puede deshacerlo. (Estas herramientas tenían una página propia; ahora están junto a las demás herramientas de escritura).

## Agregar un instrumento

Presione **Agregar instrumento** y elija uno de su menú. El pentagrama se agrega debajo de los demás, con el nombre del instrumento (el nombre se dibuja a la izquierda de la primera línea, como en una partitura impresa), con su clave, la clave de la partitura y los silencios, y Euterpes lo lleva a la página de Escritura para completarlo.

Un instrumento transpositor se escribe tal como su intérprete lo lee y toca en tono de concierto: un clarinete en pentagrama de si bemol está escrito en un tono más alto de lo que suena, en su propia clave, y Euterpes lo sabe (`\transposition` de LilyPond).

Los instrumentos son flautín, flauta, oboe, clarinete en si bemol, fagot, trompa en fa, trompeta en si bemol, trombón, tuba, violín, viola, violonchelo, contrabajo y piano.

## Cambiar el instrumento de un pentagrama

Presione **Cambiar instrumento**, elija el pentagrama y luego el instrumento (una partitura con un pentagrama enumera los instrumentos a la vez). Euterpes escribe en ese pentagrama el nombre del instrumento, su sonido (`midiInstrument`), su transposición y su clave; las notas permanecen tal como están escritas y el resto de la configuración del pentagrama también permanece. Un piano no cambia ninguna clave, ya que sus dos pentagramas tienen una cada uno. La música escrita fuera de cualquier `\new Staff` recibe uno. Si un pentagrama no se puede cambiar sin cambiar otro, como dos pentagramas que comparten la música que contiene su clave, Euterpes lo dice y deja el texto como está.

Con una [fuente de sonido](playback.md#tu-propia-fuente-de-sonido), el pentagrama reproduce el sonido del instrumento.

## Comprobar el registro de un pentagrama

Pulsa **Instrumentos…**. La ventana **Instrumentos** se abre junto a la partitura, sin bloquearla. En **Un pentagrama de la partitura**, elige un **Pentagrama**. Euterpes deduce el instrumento por su nombre y comprueba de inmediato el registro; cambia **Interpretado por** para probar otro. El resultado es «Cada nota encaja» o una lista de notas fuera del registro con sus compases. Haz clic en una para seleccionarla en la partitura; la ventana sigue abierta para continuar. **Usar para este pentagrama** asigna ese instrumento. La ventana también permite añadir, nombrar, ordenar y eliminar pentagramas, y extraer una parte.

Los rangos son rangos escritos, desde la nota práctica más baja hasta la más alta. En un
pentagrama con un instrumento, las notas fuera de su registro se dibujan en rojo en la
pantalla; las exportaciones y las impresiones no cambian.

## Extraer una parte

Pulsa **Extraer parte** y elige un pentagrama del menú (o pulsa **Extraer esta parte…** en la ventana Instrumentos). Euterpes guarda ese pentagrama como una partitura independiente en el archivo que elijas: conserva su texto, incluidas las ligaduras de expresión, dinámicas, indicaciones y letras, y elimina los demás pentagramas. El original no se modifica.
