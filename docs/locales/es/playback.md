# Reproducción y metrónomo

![La barra inferior y la página Metrónomo](../../../website/assets/screenshots/metronome-light.png)

## Reproducir una partitura

Pulsa **Espacio** en la partitura, **Ctrl+Espacio** en cualquier sitio, o el botón verde Reproducir. El cursor sigue la música; pulsa otra vez para pausar. Puedes desplazarte mientras suena (la rueda, las barras de desplazamiento, el botón central, las flechas de página): la vista se queda donde la pusiste, y vuelve a seguir al cursor cuando este vuelve a estar a la vista o tras cuatro segundos sin tocarla. **Ctrl+.** detiene y vuelve al inicio.

Para empezar en otro sitio, haz clic derecho en la música y elige *Reproducir desde aquí*, o bien, en Lectura, pulsa una nota y luego Reproducir. La **franja sobre la barra inferior** muestra la pieza entera y por dónde va, con los compases que se repiten sombreados: deja el ratón encima para leer qué compás hay ahí, haz clic para ir a ese compás o arrastra para recorrer la pieza, también mientras suena.

El sonido proviene de un sintetizador interno, no de una orquesta muestreada. Para oír otra cosa, añade [tu propio soundfont](#tu-propio-soundfont).

Dentro de Euterpes, las posiciones escritas son fracciones exactas de una redonda; solo se convierten en segundos en la tarjeta de sonido, así que las repeticiones, las quiálteras y los cambios de tempo no se desfasan.

La partitura se reproduce como la leería un músico: respeta las repeticiones y sus finales, y el primer *D.C.* (da capo) o *D.S.* (dal segno) escrito sobre una nota. Al final de ese compás, vuelve al inicio o al segno y continúa sin repetir (cada repetición se toma una vez, con su último final), deteniéndose al final del compás marcado *Fine* para *al Fine* o saltando del primer signo de coda al segundo para *al Coda*. Si un *D.S.* no tiene segno en la partitura, se reproduce tal como está escrito.

La barra inferior tiene:

| Control | Función |
|---|---|
| Reproducir, Detener | Iniciar, pausar y detener. |
| Tempo | La velocidad como porcentaje del tempo escrito, de 25 a 400. La partitura no cambia. |
| Metrónomo | Inicia y detiene el metrónomo. Su flecha abre la página Metrónomo y fija la cuenta previa. Su icono, un pequeño péndulo, oscila mientras el metrónomo marca. |
| Bucle | Repite los compases de las notas seleccionadas o los elegidos con Alt y un arrastre sobre la partitura (o desde el panel Práctica). Aparecen sombreados, y el botón los nombra («Compases 5 a 8»); un clic en él termina el bucle. Consulta [Practicar](practice.md#bucle). |
| Velocidad constante | Espacia las notas por tiempo, de modo que el cursor se mueva a la misma velocidad a lo largo de cada línea de la pieza. El compás más denso de la pieza marca la velocidad, así que la música densa se reparte en más líneas en lugar de amontonarse; solo se comprime un compás demasiado largo para una línea. |
| Micrófono | Mantener el micrófono cerrado, lo pida quien lo pida. |
| Sonido | Silenciar todo el programa. |

Las palabras que cambian el tempo se interpretan: *rit.*, *rall.* y *ritardando*
reducen la velocidad; *accel.* y *stringendo* la aumentan, gradualmente desde su nota
hasta *a tempo*, la siguiente indicación de tempo o palabra similar, una barra
doble, final o de repetición, o el final. *poco* hace el cambio más pequeño y *molto*,
más grande. El metrónomo y la práctica siguen el cambio.

Las notas bajo una ligadura de expresión se oyen unidas: cada una sigue sonando un instante sobre la siguiente, como en el legato de un intérprete, y la última nota de la ligadura se suelta a tiempo.

**Reproducción ▸ Solo** reproduce un solo pentagrama, por ejemplo una mano de una pieza
de piano; **Todas las partes** recupera los demás, y abrir otra pieza también lo hace.
El sonido exportado siempre contiene todos los pentagramas.

Puede que la sintaxis, las articulaciones o las dinámicas no admitidas no suenen como esperas. El texto siempre manda.

## El metrónomo

Hay un solo metrónomo, con un solo interruptor: el botón **Metrónomo** de la barra inferior y **Iniciar** y **Detener** en la página **Metrónomo** (**Ctrl+4**, o la flecha del botón) son el mismo interruptor. Apágalo en un sitio y estará apagado en todas partes. Siempre está apagado cuando se inicia Euterpes.

Mientras está encendido, marca el tiempo junto con la partitura cuando esta suena, en cada tiempo y con acento en el primero de cada compás, siguiendo el compás, las anacrusas y los cambios de tempo de la partitura. Cuando la partitura llega al final, sigue marcando por sí solo al tempo de la página Metrónomo. **Detener** detiene a la vez la partitura y el metrónomo, igual que el final de una sesión de práctica.

**La página Metrónomo** tiene un gran péndulo oscilante, el tempo con su nombre italiano, **−** (más lento) y **+** (más rápido), los tiempos por compás y **Pulsar** (pulsa al tempo que quieras y el metrónomo lo sigue). También puedes agarrar la varilla: la altura a la que la arrastres fija el tempo (más arriba es más lento, como con la pesa de un metrónomo mecánico), y al soltarla el metrónomo empieza a ese tempo, oscilando desde el lado en que la soltaste. Un clic sobre la varilla en movimiento lo detiene. Los tempos van de 30 a 250 por minuto. **Vista** muestra el tiempo de otra forma en lugar del péndulo: una **barra de tiempos** (una marca por cada tiempo, que se va llenando a lo largo del compás), una **bola oscilante** (llega a un extremo con cada clic), un **círculo** (un sector que crece hasta completar el círculo a lo largo del compás, con una marca por cada tiempo) o un **polígono** (una figura con un lado por cada tiempo: una bola recorre un lado en cada tiempo y choca con el siguiente en el clic, que se ilumina; al terminar el compás está de nuevo donde empezó). El primer tiempo de cada compás se ilumina con el color de acento. La página recuerda la vista.

**Cuenta previa antes de que empiece la partitura** (en la página, o *Cuenta previa antes de tocar* en la flecha del botón de la barra inferior) fija cuántos compases, hasta cuatro, marca el metrónomo después de pulsar Reproducir y antes de que la música empiece desde el principio. Está *Desactivado* de forma predeterminada: la música empieza de inmediato.

Mientras el metrónomo marca, en cualquier página, oscila el pequeño péndulo de su botón en la barra inferior. Puedes desactivar el péndulo pequeño en Opciones.

El metrónomo también puede oscilar **detrás de la partitura**, grande y pálido, para ver el pulso sin apartar la vista de las notas. Marca *Mostrarlo detrás de la partitura* en la flecha del botón de la barra inferior y ajusta allí su **tamaño**: se ve mientras el menú está abierto, así que ves el tamaño al elegirlo. Después aparece siempre que el metrónomo marca, con la vista elegida en la página Metrónomo. Las dos opciones están también en Opciones.

## Tu propio soundfont

*Opciones ▸ Sonido* te permite añadir un archivo SoundFont 2 (`.sf2`).

1. Elige **Añadir un soundfont…** y escoge el archivo.
2. Elige qué instrumento toca en **Sonido de la música** y cuál en **Sonido del tono del afinador** (o déjalos en *Sintetizador interno* y *Tono de afinación sencillo*).
3. **Guardar una copia en la carpeta propia del programa** copia el archivo en la carpeta de datos de Euterpes. Si no, el archivo se queda donde está y se lee desde allí.
4. En **Tus soundfonts**, **Usar** junto a *Sintetizador interno* vuelve a él, y **Usar** junto a un archivo que añadiste antes vuelve a tomar ese. **Eliminar** (para una copia) o **Eliminar de la lista** quita un archivo de la lista; tu archivo original no se toca.

Un pentagrama que indica su propio sonido (el `midiInstrument` de LilyPond, que escribe [dar un instrumento a un pentagrama](composition.md)) toca ese sonido General MIDI de tu soundfont; los demás pentagramas, y los que tengan un sonido que falte en el archivo, tocan el instrumento que elegiste. El sintetizador interno tiene un solo sonido para todo.

Los archivos WAV, FLAC, MP3 y Ogg Vorbis exportados usan el sonido elegido. Sin un soundfont, todo funciona con el sintetizador interno. Un archivo que no se puede usar se rechaza indicando el motivo.

## Exportar el sonido

*Exportar como WAV*, *Exportar como FLAC*, *Exportar como MP3* y *Exportar como Ogg Vorbis* generan la interpretación en segundo plano, con la barra inferior mostrando cuánto lleva, y escriben el archivo solo donde elijas. Consulta [Importar y exportar](import-export.md#audio).
