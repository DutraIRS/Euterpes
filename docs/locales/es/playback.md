# Reproducción y metrónomo

![La barra inferior y la página del metrónomo](../../../website/assets/screenshots/metronome-light.png)

## Reproducir una partitura

Presione **Ctrl+Espacio** o el botón verde Reproducir. El cursor sigue la música; presione nuevamente para hacer una pausa. Puedes desplazarte mientras se reproduce (la rueda, las barras de desplazamiento, el botón central, las flechas de página): la vista permanece donde la colocaste y sigue al cursor nuevamente una vez que el cursor vuelve a estar a la vista o después de cuatro segundos sin tocar. **Ctrl+.** se detiene y regresa al inicio.
El sonido proviene de un sintetizador incorporado, no de una orquesta muestreada. Para otro sonido, añade [tu propia fuente de sonido](#tu-propia-fuente-de-sonido).

Las posiciones escritas son fracciones exactas de una nota entera dentro de Euterpes; se convierten en segundos sólo en la tarjeta de sonido, por lo que las repeticiones, los grupos irregulares y los cambios de tempo se mantienen al mismo ritmo.

La partitura se reproduce como la leería un músico: respeta las repeticiones y sus finales, y el primer *D.C.* (da capo) o *D.S.* (dal segno) escrito sobre una nota. Al final de ese compás, vuelve al inicio o al segno y continúa sin repetir (cada repetición se toma una vez, con su último final), deteniéndose al final del compás marcado *Fine* para *al Fine* o saltando del primer signo de coda al segundo para *al Coda*. Si un *D.S.* no tiene segno en la partitura, se reproduce tal como está escrito.

La barra en la parte inferior tiene:

| Control | Función |
|---|---|
| Reproducir, detener | Iniciar, pausar y detener. |
| Tempo | La velocidad como porcentaje del tempo escrito, de 25 a 400. La partitura no cambia. |
| Metrónomo | Inicia y detiene el metrónomo. Su flecha abre la página Metrónomo y establece la cuenta atrás. A su lado, un pequeño péndulo oscila mientras suena el metrónomo. |
| Bucle | Repite los compases de las notas seleccionadas o los elegidos con Alt y un arrastre sobre la partitura (o desde el panel Práctica). Aparecen sombreados. Consulta [Practicar](practice.md#bucle). |
| Velocidad constante | Espacia las notas por tiempo, de modo que el cursor se mueva a la misma velocidad a lo largo de cada línea de la pieza. El compás más concurrido de la pieza marca la velocidad, por lo que la música densa se extiende en más líneas en lugar de amontonarse; sólo se aprieta un compás demasiado largo para una línea. |
| Micrófono | Mantén el micrófono cerrado, lo que te pida. |
| Sonido | Silencia todo el programa. |

Las palabras que cambian el tempo se reproducen: *rit.*, *rall.* y *ritardando*
reducen la velocidad; *accel.* y *stringendo* la aumentan, gradualmente desde su nota
hasta *a tempo*, la siguiente indicación de tempo o palabra similar, una línea divisoria
doble, final o de repetición, o el final. *poco* hace el cambio más pequeño y *molto*,
más grande. El metrónomo y la práctica siguen el cambio.

**Reproducción ▸ Solo** reproduce un solo pentagrama, por ejemplo una mano de una pieza
de piano; **Todas las partes** recupera los demás, y abrir otra pieza también lo hace.
El sonido exportado siempre contiene todos los pentagramas.

Es posible que la sintaxis, las articulaciones o la dinámica de la partitura no admitida no suenen como espera. El texto es siempre la autoridad.

## El metrónomo

Hay un metrónomo, con un interruptor: el botón **Metrónomo** en la barra inferior, y **Iniciar** y **Detener** en la página **Metrónomo** (**Ctrl+4**, o la flecha del botón), son el mismo interruptor. Apágalo en un lugar y estará apagado en todas partes. Está apagado cada vez que se inicia Euterpes.

Mientras está encendido, marca los pulsos junto con la partitura, con acento en el primero de cada compás y siguiendo la métrica, las subdivisiones y los cambios de tempo. Cuando la partitura termina, continúa por sí solo al tempo de la página Metrónomo. **Detener** detiene a la vez la partitura y el metrónomo, igual que al finalizar una ejecución de práctica.

**La página Metrónomo** incluye un gran péndulo, el tempo con su nombre italiano, **−** (más lento), **+** (más rápido), pulsos por compás y **Tap** (marca el tempo que quieras y el metrónomo lo sigue). También puedes agarrar la varilla: la altura a la que la arrastres establece el tempo (cuanto más alta, más lento, como el peso de un metrónomo mecánico); al soltarla, el metrónomo comienza desde ese lado. Un clic sobre la varilla lo detiene. Los tempos van de 30 a 250 por minuto. **Ver** puede sustituir el péndulo por una **barra de pulsos** (una marca por pulso que se llena a lo largo de la barra), una **bola oscilante** (llega a un extremo con cada clic) o un **círculo** (un sector que crece hasta completar la vuelta en cada pulso). El primer pulso se ilumina con el color de acento. La página recuerda esta vista.

**Contar antes de que comience la partitura** (en la página, o *Contar antes de reproducir* en la flecha del botón de la barra inferior) establece en cuántos compases, hasta cuatro, hace clic el metrónomo después de presionar Reproducir y antes de que la música comience desde arriba. Está *Desactivado* de forma predeterminada: la música comienza de inmediato.

Mientras el metrónomo hace tictac, en cualquier página, un pequeño péndulo oscila junto a su botón en la barra inferior. Apague el péndulo pequeño en Opciones.

## Tu propia fuente de sonido

*Opciones ▸ Sonido* le permite agregar un archivo SoundFont 2 (`.sf2`).

1. Elija **Agregar un soundfont…** y elija el archivo.
2. Elija qué instrumento reproduce **la música** y cuál suena **el tono del afinador** (o déjelo en *Sintetizador incorporado* y *Tono de afinación simple*).
3. **Guarde una copia en la carpeta propia de este programa** copia el archivo en la carpeta de datos de Euterpes. De lo contrario, el archivo permanece donde está y se lee desde allí.
4. **Eliminar** vuelve al sintetizador integrado.

Un pentagrama que indica su propio sonido (mediante el `midiInstrument` de LilyPond, que [asigna un instrumento a un pentagrama](composition.md)) reproduce ese sonido General MIDI de la fuente elegida; los demás pentagramas, o aquellos cuyo sonido no esté en el archivo, usan el instrumento seleccionado. El sintetizador incorporado tiene un sonido para todo.

Los archivos WAV y MP3 exportados utilizan el sonido elegido. Sin un soundfont, todo funciona con el sintetizador incorporado. Un archivo que no se puede utilizar se rechaza con el motivo.

## Exportar el sonido

*Exportar como WAV* y *Exportar como MP3* renderizan la interpretación en segundo plano y escriben el archivo solo donde elijas. Consulta [Importar y exportar](import-export.md#audio).
