# Reproducción y metrónomo

![La barra inferior y la página del metrónomo](../website/assets/screenshots/metronome-light.png)

## Reproducir una partitura

Presione **Ctrl+Espacio** o el botón verde Reproducir. El cursor sigue la música; presione nuevamente para hacer una pausa. Puedes desplazarte mientras se reproduce (la rueda, las barras de desplazamiento, el botón central, las flechas de página): la vista permanece donde la colocaste y sigue al cursor nuevamente una vez que el cursor vuelve a estar a la vista o después de cuatro segundos sin tocar. **Ctrl+.** se detiene y regresa al inicio.
El sonido proviene de un sintetizador incorporado, que no es una orquesta muestreada. Para escuchar algo más, agregue [su propio soundfont](#your-own-soundfont).

Las posiciones escritas son fracciones exactas de una nota entera dentro de Euterpes; se convierten en segundos sólo en la tarjeta de sonido, por lo que las repeticiones, los grupos irregulares y los cambios de tempo se mantienen al mismo ritmo.

La partitura se reproduce mientras la lee un músico: repeticiones y sus finales, y el primer *D.C.* (da capo) o *D.S.* (dal segno) escrito en una nota. En el end de ese compás la música vuelve al inicio o al segno y continúa reproduciéndose sin sus repeticiones (cada una vez, con su último final), deteniéndose en el end del compás marcado *Fine* para *al Fine*, o saliendo en el primer signo de coda para el segundo para *al Coda*. Un *D.S.* sin segno en la partitura se reproduce tal como está escrito.

La barra en la parte inferior tiene:

| Controlar | Qué hace |
|---|---|
| Reproducir, detener | Iniciar, pausar y detener. |
| Tiempo | La velocidad como porcentaje del tempo escrito, 25 a 400. La partitura no cambia. |
| Metrónomo | Inicia y detiene el metrónomo. Su flecha abre la página Metrónomo y establece la cuenta atrás. A su lado, un pequeño péndulo oscila mientras suena el metrónomo. |
| Bucle | Compáses de repetición: los de las notas seleccionadas, o bien los compases elegidos con Alt y un arrastre sobre la partitura (o en el panel Práctica). Están sombreados. Ver [Practicando](practice.md#loop). |
| Velocidad constante | Espacia las notas por tiempo, de modo que el cursor se mueva a la misma velocidad a lo largo de cada línea de la pieza. El compás más concurrido de la pieza marca la velocidad, por lo que la música densa se extiende en más líneas en lugar de amontonarse; sólo se aprieta un compás demasiado largo para una línea. |
| Micrófono | Mantén el micrófono cerrado, lo que te pida. |
| Sonido | Silencia todo el programa. |

Es posible que la sintaxis, las articulaciones o la dinámica de la partitura no admitida no suenen como espera. El texto es siempre la autoridad.

## El metrónomo

Hay un metrónomo, con un interruptor: el botón **Metrónomo** en la barra inferior, y **Iniciar** y **Detener** en la página **Metrónomo** (**Ctrl+4**, o la flecha del botón), son el mismo interruptor. Apágalo en un lugar y estará apagado en todas partes. Está apagado cada vez que se inicia Euterpes.

Mientras está encendido, hace clic junto con la partitura cuando se reproduce, en cada tiempo con el acento en el primero de cada compás, siguiendo el compás, las pastillas y los cambios de tempo de la partitura. Cuando la partitura alcanza su end, avanza por sí sola al tempo de la página del metrónomo. **Stop** detiene la partitura y el metrónomo al mismo tiempo, al igual que el end de una ejecución de práctica.

**La página Metrónomo** tiene un gran péndulo oscilante, el tempo con su nombre italiano, **−** (más lento) y **+** (más rápido), tiempos por compás y **Tap** (toca el tempo que desees y el metrónomo sigue). También puedes agarrar la baqueta: la altura a la que la arrastras establece el tempo (cuanto más alto es más lento, como ocurre con el peso de un metrónomo de relojería), y al soltarla, el metrónomo se inicia en ese tempo, balanceándose desde el lado que soltaste. Un clic en el bastón giratorio lo detiene. Los tempos van de 30 a 250 por minuto. **Ver** muestra el ritmo de otra manera en lugar del péndulo: una **barra de tiempos** (una marca para cada tiempo, que se llena a lo largo de la barra), una **bola oscilante** (alcanza un end con cada clic) o un **círculo** (una porción que crece hasta convertirse en un círculo completo sobre la barra, un tic por cada tiempo). El primer latido de una barra se ilumina en el color de acento. La página recuerda la vista.

**Contar antes de que comience la partitura** (en la página, o *Contar antes de reproducir* en la flecha del botón de la barra inferior) establece en cuántos compases, hasta cuatro, hace clic el metrónomo después de presionar Reproducir y antes de que la música comience desde arriba. Está *Desactivado* de forma predeterminada: la música comienza de inmediato.

Mientras el metrónomo hace tictac, en cualquier página, un pequeño péndulo oscila junto a su botón en la barra inferior. Apague el péndulo pequeño en Opciones.

## Tu propio soundfont

*Opciones ▸ Sonido* le permite agregar un archivo SoundFont 2 (`.sf2`).

1. Elija **Agregar un soundfont…** y elija el archivo.
2. Elija qué instrumento reproduce **la música** y cuál suena **el tono del afinador** (o déjelo en *Sintetizador incorporado* y *Tono de afinación simple*).
3. **Guarde una copia en la carpeta propia de este programa** copia el archivo en la carpeta de datos de Euterpes. De lo contrario, el archivo permanece donde está y se lee desde allí.
4. **Eliminar** vuelve al sintetizador integrado.

Un pentagrama que nombra su propio sonido (el `midiInstrument` de LilyPond, que [le da un instrumento a un pentagrama] (composition.md) escribe) reproduce ese sonido General MIDI de tu soundfont; todos los demás pentagramas, y un pentagrama cuyo sonido carece el archivo, tocan el instrumento que usted eligió. El sintetizador incorporado tiene un sonido para todo.

Los archivos WAV y MP3 exportados utilizan el sonido elegido. Sin un soundfont, todo funciona con el sintetizador incorporado. Un archivo que no se puede utilizar se rechaza con el motivo.

## Exportar el sonido

*Exportar como WAV* y *Exportar como MP3* renderizan el rendimiento en segundo plano y escriben el archivo solo donde usted elija. Consulte [Importar y exportar](import-export.md#audio).
