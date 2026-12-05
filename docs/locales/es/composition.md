# Composición: instrumentos, registros y partes

El grupo **Instrumentos** de la pestaña **Partitura** añade instrumentos a una partitura, comprueba si cada pentagrama se ajusta al registro de su instrumento y guarda un pentagrama como parte independiente. Cada cambio se realiza en el texto, por lo que **Ctrl+Z** puede deshacerlo. (Estas herramientas tenían una página propia; ahora están junto a las demás herramientas de escritura).

## Añadir un instrumento

Pulsa **Añadir instrumento** y elige uno de su menú. El pentagrama se añade debajo de los demás, con el nombre del instrumento (el nombre se dibuja a la izquierda de la primera línea, como en una partitura impresa), con su clave, la armadura de la partitura y silencios, y Euterpes te lleva a la página Escribir para rellenarlo.

Un instrumento transpositor se escribe tal como lo lee su intérprete y se reproduce en sonido real: el pentagrama de un clarinete en si bemol se escribe un tono más alto de lo que suena, en su propia tonalidad, y Euterpes lo sabe (`\transposition` de LilyPond).

Los instrumentos son flautín, flauta, oboe, clarinete en si bemol, fagot, trompa en fa, trompeta en si bemol, trombón, tuba, violín, viola, violonchelo, contrabajo y piano.

## Cambiar el instrumento de un pentagrama

Pulsa **Cambiar instrumento**, elige el pentagrama y luego el instrumento (en una partitura con un solo pentagrama, la lista de instrumentos aparece directamente). Euterpes escribe en ese pentagrama el nombre del instrumento, su sonido (`midiInstrument`), su transposición y su clave; las notas permanecen tal como están escritas y el resto de la configuración del pentagrama también permanece. Un piano no cambia ninguna clave, ya que sus dos pentagramas tienen una cada uno. La música escrita fuera de cualquier `\new Staff` recibe uno. Si un pentagrama no se puede cambiar sin cambiar otro, como dos pentagramas que comparten la música que contiene su clave, Euterpes lo dice y deja el texto como está.

Con un [soundfont](playback.md#tu-propio-soundfont), el pentagrama pasa a tocar con el sonido del instrumento.

## Comprobar el registro de un pentagrama

Pulsa **Instrumentos…**. La ventana **Instrumentos** se abre junto a la partitura, sin bloquearla. En **Un pentagrama de la partitura**, elige un **Pentagrama**. Euterpes deduce el instrumento por su nombre y comprueba de inmediato el registro; cambia **Tocado por** para comprobarlo con otro. El resultado es «Todas las notas caben» o una lista de las notas fuera del registro con sus compases. Pulsa una para verla seleccionada en la partitura; la ventana sigue abierta para la siguiente. **Usar en este pentagrama** da ese instrumento al pentagrama. La ventana también permite añadir, nombrar, ordenar y quitar pentagramas, y extraer una parte.

Los registros son registros escritos, desde la nota practicable más grave hasta la más aguda. En un
pentagrama con un instrumento, las notas fuera de su registro se dibujan en rojo en la
pantalla; las exportaciones y las impresiones no cambian.

## Extraer una parte

Pulsa **Extraer parte** y elige un pentagrama del menú (o pulsa **Extraer esta parte…** en la ventana Instrumentos). Euterpes guarda ese pentagrama como una partitura independiente en el archivo que elijas: el texto de la partitura sin los demás pentagramas, así que la parte conserva sus ligaduras de expresión, dinámicas, palabras y letra. El original no se modifica.
