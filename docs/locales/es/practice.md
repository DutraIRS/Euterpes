# Practicar

Abre **Práctica** (**Ctrl+2**). Euterpes toca el resto de la música mientras tú tocas tu parte, y te dice cómo te fue.

![La página Práctica](../../../website/assets/screenshots/practice-light.png)

## Dónde está cada cosa

La pestaña **Práctica** de la cinta (solo aparece en esta página, junto a Vista) empieza con lo que toda sesión necesita: **Empezar a practicar** y **Reiniciar**, tu **Parte** y el **Tempo**. Lo que se fija una sola vez está detrás del botón **Configuración**, que dice con qué tocas tus notas: púlsalo para mostrar o recoger **Entrada** y **En la partitura**. Al lado de esta pestaña hay tres ejercicios, cada uno en su propia pestaña y con su propio pentagrama: el [juego de ritmo](#juego-de-ritmo), la [lectura a primera vista](#lectura-a-primera-vista) y el [dictado](#dictado). Ninguno de ellos toca la pieza abierta, y las elecciones de cada uno se recuerdan. En la [aplicación de Android](android.md), los tres son pestañas de la página Práctica. El panel de la izquierda, en el lugar que ocupa el texto en la página Escribir, contiene **Cómo fue**, el **Bucle**, **Grabación** y, al pie, **Qué practicar después**. Su lengüeta en el divisor lo recoge y lo vuelve a mostrar, y arrastrar el divisor fija su ancho; ambas cosas se recuerdan.

## Iniciar una sesión

1. **Parte.** Elige el pentagrama que tocarás: *Mano derecha*, *Mano izquierda*,
   un pentagrama por el nombre de su instrumento (*Flauta*, *Trompa en fa*) o por su
   número y clave si no tiene nombre. Marca varios para tocarlos juntos, como las dos manos.
2. **Tempo.** Elige cómo se comporta la música:
   - **Espérame** se detiene en cada nota hasta que la tocas. Las teclas pulsadas antes
     de que la música llegue a una nota no cuentan para ella, sean correctas o no: la
     música espera en cada nota, aunque pulses muchas teclas por adelantado.
   - **Mantener el tempo** sigue al tempo fijado en la barra inferior. Cada nota se evalúa como *correcta*, *adelantada*, *atrasada*, *incorrecta* u *omitida*. Una tecla equivocada tocada donde tocaba una nota es un solo error: cuenta como incorrecta, no también como omitida.
3. **Entrada**, detrás de **Configuración**. Elige *Teclas en pantalla y del ordenador*, un teclado MIDI (aparece como *MIDI: nombre*; **Buscar teclados MIDI de nuevo** actualiza la lista) o *Micrófono (una voz)*.
4. Pulsa **Empezar a practicar**, o Reproducir en la barra inferior (**Espacio** en la partitura, **Ctrl+Espacio** en cualquier sitio): en la página Práctica, empieza una sesión. **Detener** (**Ctrl+.**) la termina, y con ella el metrónomo. **Reiniciar**, al lado de *Empezar a practicar* (**Ctrl+R**), vuelve a empezar la sesión desde el principio, o desde el inicio del bucle, con las marcas borradas; la sesión sin terminar no cuenta en tu historial.

**Deberías ver** el cursor avanzar hasta tu primera nota. En *Mantener el tempo*, cada nota se marca en la partitura mientras tocas y, al detenerte, un resumen indica cuántas de las notas esperadas encontraste y qué proporción fue a tiempo.

También en el grupo **Entrada**:

- **Oír también mi parte** toca tu parte junto con el resto.
- **Hacer sonar las notas que toco** hace que suenen las notas que tocas (activado de forma predeterminada).
- **Vale cualquier octava** acepta la nota correcta en cualquier octava. Útil con el micrófono, o para una voz a una octava de distancia.

### Cuánto se mantiene cada nota

En *Mantener el tempo*, y en el juego de ritmo y la lectura a primera vista, una nota también se evalúa al terminar: si la sueltas bastante antes de su final, es *demasiado corta*; si la mantienes bastante más allá, hasta la nota siguiente o un silencio, queda *sostenida demasiado*. Cada una de estas es una segunda marca sobre una nota ya encontrada, en el color de las notas adelantadas y atrasadas, y se cuenta bajo el resumen solo cuando la hay. Una nota mantenida demasiado poco o demasiado cuenta como la mitad de una nota correcta en la cifra grande, y una sesión solo es perfecta si cada nota se mantiene toda su duración.

Las teclas y un teclado MIDI siempre indican cuándo se suelta una nota, y el pedal de resonancia de un teclado MIDI cuenta: una tecla soltada con el pedal pisado se mantiene hasta que el pedal se levanta. El micrófono solo oye el final de una nota en un instrumento que sostiene su sonido, como una flauta, un violín o una voz. Un piano o una guitarra se apagan solos, así que con el micrófono no se evalúan sus duraciones, ni tampoco las notas de los juegos, que no indican ningún instrumento.

### Teclas en pantalla

Con *Teclas en pantalla y del ordenador* aparece un piano, con las 88 teclas, de La0 a Do8. En una ventana baja está recogido cuando se abre la página; su lengüeta lo sube. Púlsalo, o toca con las teclas del ordenador: **A W S E D F T G Y H U J** forman una octava desde Do, **K O L P ; '** la continúan, y **Z** y **X** bajan y suben una octava. Consulta [Atajos de teclado](keyboard-shortcuts.md#el-teclado-en-pantalla).

### Micrófono

El micrófono sigue una sola voz cada vez. Solo se abre mientras la práctica (o el afinador) escucha, y lo que oye nunca se guarda. El botón del micrófono de la barra inferior lo silencia para todo el programa. Consulta [Privacidad](privacy.md).

## Retardo de entrada

Cada nota que tocas llega al programa con unos milisegundos de retraso, y el retardo varía de una entrada a otra.

1. Pulsa **Calibrar** junto a la lista de entradas.
2. Pulsa cualquier nota, o cualquier tecla, siguiendo los clics.
3. Se mide la distancia mediana entre clic y pulsación, y se fija como retardo de entrada.

**Deberías ver** «Retardo de entrada: n ms. Queda fijado para practicar». También puedes fijarlo a mano en *Opciones ▸ Práctica ▸ Retardo de entrada al practicar* (de 0 a 400 ms). Súbelo cuando las notas tocadas a tiempo cuenten como atrasadas.

## Bucle

Repite los compases que te resulten difíciles.

**La forma más rápida:** selecciona las notas (pulsa una y, con Mayús, otra), y luego pulsa el botón **Bucle** de la barra inferior. Se repiten los compases en los que están esas notas. El botón los nombra, en todas las páginas, y un clic en él termina el bucle.

**Otras formas:** haz clic derecho en un compás y elige *Repetir en bucle desde aquí* o *Repetir en bucle hasta aquí*. O mantén pulsado **Alt** y haz clic o arrastra sobre los compases de la partitura, o fija *Desde el compás* y *a* en el panel de la izquierda; luego pulsa **Bucle** o marca **Repetir compases**. Sin notas seleccionadas, Bucle repite los compases elegidos así (del 1 al 4 si nunca se eligieron).

Los compases que se repiten aparecen sombreados en la partitura, y la reproducción vuelve a su inicio cada vez que llega a su final, también en la reproducción normal.

Marca **Empezar más despacio y acelerar** para *Empezar en* un porcentaje del tempo escrito y *Acelerar en* un paso *cada vez*, hasta el 100 por ciento. La casilla Tempo vuelve a aplicarse cuando el bucle está desactivado.

En **Espérame**, la música espera en las notas del bucle en cada pasada. En **Mantener el tempo**, cada pasada se evalúa por separado, y las marcas muestran la pasada en curso. Solo cuentan para el resultado las notas dentro del bucle.

## Lo que muestra la partitura mientras tocas

En **En la partitura**, detrás de **Configuración**, hay tres opciones, cada una independiente y recordada:

- **Mostrar lo que toqué, como sombra** rodea en azul cada nota que tocas, a la altura y en el momento en que la tocaste, con una fina barra azul debajo que dura lo que mantuviste la tecla. Una nota tocada bien aparece rodeada alrededor de la cabeza escrita, para que también la veas; las notas adelantadas, atrasadas e incorrectas se distinguen aparte. Las teclas pulsadas durante una cuenta previa no dejan sombra.
- **Hacer que la nota del cursor palpite** hace que se hinche y se encoja una vez. En Espérame, el acorde que espera la música late hasta que lo tocas.
- **Mostrar la duración de las notas como barras** dibuja tras cada nota una barra de su duración, como en un editor de piano, coloreada según cómo la tocaste.

## Como un juego de ritmo

Para sentirlo como un juego de ritmo, elige **Seguimiento** en la pestaña Vista de la cinta (o *Ver ▸ Seguir el cursor en una línea*): la pieza se convierte en una línea sin fin en el centro de la vista, la clave, la armadura y el compás se quedan fijos a la izquierda, y los compases se deslizan hacia un cursor que no se mueve. Con el cursor **Punto que rebota** (*Opciones ▸ Práctica ▸ Estilo del cursor*) una bola cae sobre cada nota en el momento justo. El estilo del cursor (una barra, un punto, el punto que rebota o un emoji) se aplica en cuanto se elige, tanto al reproducir la partitura como al practicar.

*Opciones ▸ Práctica* también elige los **efectos**. En la nota acertada, **Palpitar la cabeza de cada nota acertada** hace que su cabeza se hinche una vez, y **Agrandar y agitar toda la nota acertada** sacude la nota entera; el palpitar de la nota del cursor, mientras espera, es un interruptor propio de arriba: **Hacer que la nota del cursor palpite**. Los demás brotan de cada nota acertada: un anillo que se expande, un aura brillante, chispas volando, estrellas titilantes, corazones flotantes o **fuegos artificiales** (chispas que suben, describen un arco y caen), solos o juntos. El anillo y el aura dicen cómo fue la nota: verde si fue correcta y a tiempo, ámbar si fue correcta pero adelantada o atrasada (o los colores elegidos en *Opciones ▸ Accesibilidad ▸ Colores del resultado*). **Movimiento tranquilo**, en la misma página Accesibilidad, detiene todos estos movimientos a la vez. Las chispas, las estrellas, los corazones y los fuegos artificiales toman la paleta elegida en *Colores de los efectos*: todos los colores, salvo que elijas otra. Una nota incorrecta u omitida no lanza nada, y su color en la partitura dice qué pasó.

## Juego de ritmo

La pestaña **Ritmo** muestra unos compases de ritmo para tocar a tiempo. La música está hecha como una frase: un compás vuelve, otro le responde y el último compás cierra con una nota larga.

1. Elige un **nivel**: el *1* tiene negras y blancas (en 3/4 el último compás cierra con una blanca con puntillo); el *2* añade silencios, blancas con puntillo y redondas; el *3* añade corcheas; el *4* añade notas con puntillo, silencios de corchea y 6/8; el *5* añade semicorcheas, síncopas y 5/4; el *6* añade notas ligadas sobre la barra de compás, 9/8 y 12/8. Elige cuántos **Compases** (de 1 a 8) y el **Tempo**, en pulsos por minuto.
2. **Escuchar**, o Reproducir en la barra inferior, toca el ritmo después de un compás de clics, para que oigas cómo va.
3. Pulsa **Iniciar**, o Espacio. Después de un compás de clics, toca el ritmo: pulsa cualquier tecla del ordenador o el botón **Pulsar**, o toca cualquier nota en la entrada elegida en la pestaña Práctica, un teclado MIDI o el micrófono. Mantén cada nota toda su duración: una blanca se mantiene dos pulsos (consulta [Cuánto se mantiene cada nota](#cuánto-se-mantiene-cada-nota)). La altura nunca cuenta. **Clic en cada pulso** mantiene los clics mientras tocas. **Detener**, o Esc, termina el intento.

**Deberías ver** cada nota coloreada en el pentagrama a medida que se evalúa, como en *Mantener el tempo*: a tiempo, adelantada, atrasada u omitida, con la misma tolerancia y el mismo [retardo de entrada](#retardo-de-entrada). Al final, una cifra grande da la proporción a tiempo, y una línea debajo cuenta cada tipo. Pulsa **Iniciar** para volver a intentar los mismos compases, o **Ritmo nuevo** para otros.

## Lectura a primera vista

La pestaña **Lectura a primera vista** muestra unos compases que nunca has visto, para tocarlos una sola vez, a primera vista, a tiempo y a la altura escrita.

1. Elige un **nivel** (el mismo que en el dictado, más abajo), cuántos **Compases**, una clave y el **Tempo**. Cada nivel empieza con un tempo lento propio.
2. Lee los compases. **Escuchar**, o Reproducir en la barra inferior, los toca, si quieres oírlos antes; **Compases nuevos** crea otros.
3. Pulsa **Iniciar**, o Espacio. Después de un compás de clics, toca los compases una vez en la entrada elegida en la pestaña Práctica: un teclado MIDI, el micrófono o el piano en pantalla. **Detener**, o Esc, termina el intento.

**Deberías ver** cada nota coloreada a medida que se evalúa, la altura y el momento a la vez, como en una sesión de práctica, y al final la proporción de notas correctas y una línea que cuenta cada tipo.

## Dictado

La pestaña **Dictado** toca una melodía breve para que la escribas, en un pentagrama propio dentro de la pestaña. Las herramientas de escritura están en la cinta de la pestaña, y la pieza abierta nunca se toca.

1. Elige un **nivel**: el *1* avanza por grados conjuntos en do, sol o fa mayor, en negras y blancas; el *2* añade terceras, silencios, re y si bemol mayor; el *3* añade saltos hasta la quinta y corcheas; el *4* añade notas con puntillo, 6/8 y tonalidades de tres sostenidos o bemoles; el *5* añade tonalidades menores, ligaduras, articulación y dinámica; el *6* añade saltos amplios, semicorcheas y tonalidades de cuatro sostenidos o bemoles. Elige cuántos **Compases** y una clave. La tonalidad y la indicación de compás se muestran encima del pentagrama. Como en el juego de ritmo, un compás vuelve, otro le responde y la melodía termina en casa, en la tónica.
2. **Reproducir** toca la melodía después de un compás de clics. Escúchala tantas veces como quieras.
3. Escribe lo que oyes en el pentagrama, que ya tiene la clave, la armadura y el compás de la melodía: elige un valor en **Nota** y haz clic en el pentagrama, como en la página Escribir, aunque aquí una nota no suena al colocarla, con **Silencios**, **Alteraciones**, **Articulaciones** y **Dinámicas** al lado. La ligadura (‿) en **Nota** liga la nota en la que haces clic a la siguiente, para una nota que se mantiene más allá de la barra de compás (nivel 5). Con **Dar la primera nota**, el pentagrama empieza con la primera nota de la melodía. **Deshacer** (o Ctrl+Z) quita el último cambio, y **Borrar** vuelve a empezar.
4. Pulsa **Comprobar**.

**Deberías ver** el total sobre 100 y, debajo, seis apartados, cada uno evaluado por separado:

- **Intervalos** (20): los pasos de cada nota a la siguiente. Una melodía escrita un tono más alta tiene bien todos los intervalos.
- **Altura** (20): las notas mismas, en la octava correcta.
- **Ritmo** (20): dónde empieza cada nota y cuánto dura (una ligadura une sus notas).
- **Articulación** (15): staccato, acentos y las demás marcas.
- **Dinámicas** (10): la dinámica de cada nota.
- **Silencios y ligaduras** (15): los silencios, dónde están y cuánto duran, y las notas ligadas.

Cuando la melodía no tiene marcas de un tipo, ese apartado sigue a las notas que tienes en el momento correcto, así que un pentagrama vacío no puntúa nada. Después, la melodía aparece bajo tu respuesta tal como se escribió, cada nota en verde cuando tu respuesta la tiene a la altura y en el momento correctos, y en rojo cuando no. **Reproducir** sigue tocando la melodía, y **Reproducir la tuya** toca tu respuesta tal como está escrita, para que oigas dónde se separan las dos. **Melodía nueva** crea otra.

## Graba una sesión y vuelve a verla

Marca **Grabar esta sesión** en el panel de la izquierda y practica como siempre. Cuando la sesión termina, se guarda, si tocaste algo. Reiniciar una sesión descarta la grabación sin terminar. Una grabación deja de crecer a los 30 minutos.

**Grabaciones…** abre las sesiones guardadas:

- Elige una a la izquierda. **Renombrar…** le da un nombre; **Eliminar** la borra del ordenador.
- **Reproducir** muestra la partitura tal como transcurrió: el cursor, el color de cada nota según se evaluó, las notas que tocaste como sombras y los efectos que tengas elegidos. Arrastra el control deslizante a cualquier momento, o haz clic en la partitura para ir al momento en que la sesión estaba ahí.
- La lista debajo de la partitura contiene cada nota adelantada, atrasada, incorrecta u omitida, con su tiempo y su compás. Pulsa una para ir a un segundo antes de ella.
- Oyes los demás pentagramas y el metrónomo tal como sonaron. Con el micrófono oyes tu propia grabación; con un teclado, las notas que tocaste, con el sonido del programa.
- **Exportar audio…** escribe esa mezcla como WAV o MP3. **Exportar vídeo…** escribe un MP4 de la partitura en movimiento con el sonido. Requiere [ffmpeg](https://ffmpeg.org/) instalado y disponible en `PATH`; Euterpes no lo descarga y el botón permanece desactivado sin él.

Cada grabación es una carpeta en `Documents\Euterpes\Recordings\<piece>`, que contiene `take.json` (el texto de la partitura tal cual, las notas, las marcas) y, con el micrófono, `microphone.wav`.

## Qué practicar después

Cada sesión terminada se suma a un pequeño historial de dónde salieron mal las notas. El panel lo convierte en hasta tres sugerencias: una mano y unos compases que siguen saliendo mal (con un botón **Repetir estos compases en bucle**), una parte que falla mucho más que las demás (practícala primero sola), una tendencia a tocar adelantado o atrasado (practica con el metrónomo), o un tipo de nota que falla más que el resto: saltos de sexta o más, notas con alteraciones, ritmos con puntillo o sincopados, pasajes rápidos, notas en líneas adicionales, acordes o una armadura.

Las notas adelantadas y atrasadas no cuentan como errores, solo las incorrectas y omitidas;
se cuentan aparte, para saber si tiendes a correr o a quedarte atrás (al menos
5 notas adelantadas o atrasadas, una cuarta parte de las tocadas). Un solo desliz no es un
patrón: un tipo de nota necesita al menos 8 intentos y 3 errores, y un compás debe haber
salido mal en dos sesiones. Hasta que haya suficiente, el panel dice «Sigue
practicando y las sugerencias aparecerán aquí».

Solo se guardan recuentos: nunca las notas que tocaste ni el nombre de la pieza (una pieza se distingue por un hash de sus notas). Los recuentos antiguos se van desvaneciendo y no se recuerdan más de 200 piezas. Los recuentos están en `practice-progress.json` en la carpeta de datos local. **Olvidar mi historial** elimina el archivo.
