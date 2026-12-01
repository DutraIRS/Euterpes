# Composición: instrumentos, rangos y partes.

El grupo **Instrumentos** de la pestaña **Partitura** agrega instrumentos a una partitura, verifica si cada pentagrama se ajusta a lo que su instrumento puede tocar y guarda un pentagrama como parte del suyo. Cada cambio se realiza en el texto, por lo que **Ctrl+Z** lo retira. (Estas herramientas tenían una página propia antes; ahora se encuentran junto con las otras herramientas de escritura).

## Agregar un instrumento

Presione **Agregar instrumento** y elija uno de su menú. El pentagrama se agrega debajo de los demás, con el nombre del instrumento (el nombre se dibuja a la izquierda de la primera línea, como en una partitura impresa), con su clave, la clave de la partitura y los silencios, y Euterpes lo lleva a la página de Escritura para completarlo.

Un instrumento transpositor se escribe tal como su intérprete lo lee y toca en tono de concierto: un clarinete en pentagrama de si bemol está escrito en un tono más alto de lo que suena, en su propia clave, y Euterpes lo sabe (`\transposition` de LilyPond).

Los instrumentos son flautín, flauta, oboe, clarinete en si bemol, fagot, trompa en fa, trompeta en si bemol, trombón, tuba, violín, viola, violonchelo, contrabajo y piano.

## Cambiar el instrumento de un pentagrama

Presione **Cambiar instrumento**, elija el pentagrama y luego el instrumento (una partitura con un pentagrama enumera los instrumentos a la vez). Euterpes escribe en ese pentagrama el nombre del instrumento, su sonido (`midiInstrument`), su transposición y su clave; las notas permanecen tal como están escritas y el resto de la configuración del pentagrama también permanece. Un piano no cambia ninguna clave, ya que sus dos pentagramas tienen una cada uno. La música escrita fuera de cualquier `\new Staff` recibe uno. Si un pentagrama no se puede cambiar sin cambiar otro, como dos pentagramas que comparten la música que contiene su clave, Euterpes lo dice y deja el texto como está.

Con un [soundfont](playback.md#your-own-soundfont), el pentagrama reproduce el sonido del instrumento.

## Verificar el alcance de un bastón

Presione **Instrumentos…**. La ventana **Instrumentos** se abre junto a la partitura, sin bloquearla. En **Un pentagrama de la partitura**, elige un **Personal**. Euterpes adivina el instrumento por el nombre del pentagrama y comprueba su alcance de inmediato; cambie **Reproducido por** para compararlo con otro. El resultado es "Cada nota encaja" o las notas fuera del rango, enumeradas con sus compases. Haga clic en uno para verlo seleccionado en la partitura, mientras la ventana permanece abierta para el siguiente. **El uso para este bastón** le da al bastón ese instrumento. La ventana también puede agregar, nombrar, ordenar y eliminar pentagramas, y extraer una parte.

Los rangos son rangos escritos, desde la nota práctica más baja hasta la más alta.

## Extraer una parte

Presione **Extraer parte** y elija el pentagrama de su menú (o presione **Extraer esta parte…** en la ventana Instrumentos). Euterpes guarda ese pentagrama como una partitura propia, en el archivo que elijas: el texto de la partitura con los otros pentagramas recortados, de modo que la parte mantenga sus insultos, dinámicas, palabras y letras. El original no se modifica.
