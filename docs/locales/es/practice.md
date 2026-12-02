# Practicar

Abre **Práctica** (**Ctrl+2**). Euterpes reproduce el resto de la música mientras interpretas tu parte y resume cómo te fue.

![La página de práctica](../../../website/assets/screenshots/practice-light.png)

## Donde están las cosas

Las opciones de una carrera se encuentran en la pestaña **Práctica** de la cinta (se muestra solo en esta página, al lado de Ver): **Tu parte**, **La música**, **Tú tocas** y **En la partitura**. El panel de la izquierda, en el lugar que ocupa el texto en la página Escribir, contiene **Bucle**, **Comenzar a practicar**, **Cómo te fue** y **Qué practicar a continuación**. Su pestaña en la división la pliega y la trae hacia atrás, y al arrastrar la división se establece su ancho; ambos son recordados.

## Iniciar una sesión

1. **Tu parte.** Elige el pentagrama que tocarás: *Mano derecha*, *Mano izquierda*,
   un pentagrama por el nombre de su instrumento (*Flauta*, *Trompa en fa*) o por su
   número y clave si no tiene nombre. Una voz a la vez.
2. **La música.** Elige cómo se comporta la música:
   - **Espérame** se detiene en cada nota hasta que la tocas. Las teclas pulsadas antes
     de que la música llegue a una nota no cuentan para ella, sean correctas o no: la
     música espera en cada nota, aunque pulses muchas teclas por adelantado.
   - **Mantener el tempo** sigue el tempo de la barra inferior. Cada nota se clasifica como *correcta*, *anticipada*, *tardía*, *incorrecta* u *omitida*.
3. **Sigues jugando.** Elige *Teclas en pantalla y de computadora*, un teclado MIDI (listado como *MIDI: nombre*; **Busca teclados MIDI nuevamente** actualiza la lista) o *Micrófono (una voz)*.
4. Pulsa **Comenzar a practicar** o Reproducir en la barra inferior (**Ctrl+Espacio**). **Detener** (**Ctrl+.**) finaliza la sesión y el metrónomo. **Reiniciar** junto a Detener (**Ctrl+R**) vuelve al inicio de la pieza o del bucle y borra las marcas; la sesión interrumpida no cuenta para el historial.

**Deberías ver** el cursor avanzar hasta tu primera nota. En *Mantener el tempo*, cada nota se marca mientras tocas y, al detenerte, un resumen indica cuántas acertaste y qué proporción fue a tiempo.

También en el grupo **Juegas en**:

- **Escucha mi parte también** juega tu parte junto con el resto.
- **Hacer sonar las notas que toco** hace que suenen las notas que tocas (activado de forma predeterminada).
- **Cualquier octava cuenta** acepta la nota correcta en cualquier octava. Útil con el micrófono o para una voz a una octava de distancia.

### Teclas en pantalla

Con *Teclas en pantalla y del ordenador* aparece un piano. Haz clic en él o usa el teclado: **A W S E D F T G Y H U J** cubren una octava desde Do, **K O L P ; '** continúa, y **Z** y **X** cambian de octava. Consulta [Atajos de teclado](keyboard-shortcuts.md#el-teclado-en-pantalla).

### Micrófono

El micrófono sigue una voz a la vez. Se abre sólo mientras el practicante (o el afinador) escucha, y lo que escucha nunca se almacena. El botón del micrófono en la barra inferior lo silencia durante todo el programa. Consulte [Privacidad](privacy.md).

## Retraso de entrada

Cada nota que tocas llega al programa con unos milisegundos de retraso y el retraso difiere entre las entradas.

1. Presione el botón del metrónomo al lado de la lista de entradas.
2. Toque cualquier nota o tecla al mismo tiempo que los clics.
3. La distancia media entre el clic y el toque se mide y se establece como retardo de entrada.

**Deberías ver** "Retraso de entrada: n ms. Está configurado para practicar". También puedes configurarlo manualmente en *Opciones ▸ Retardo de entrada cuando practicas* (0 a 400 ms). Súbelo cuando las notas tocadas a tiempo cuenten como tarde.

## Bucle

Repite los compases que te resulten difíciles.

**La forma más rápida:** seleccione las notas (haga clic en una, Shift y haga clic en otra), luego presione el botón **Bucle** en la barra inferior. Los compases esas notas se repiten.

**Otras formas:** mantén pulsado **Alt** y haz clic o arrastra sobre los compases, o establece *Desde compás* y *Hasta* en el panel izquierdo; después pulsa **Bucle** o marca **Repetir compases**. Sin notas seleccionadas, Bucle repite esos compases (1 a 4 si aún no se eligieron).

Los compases repetidos aparecen sombreados y la reproducción vuelve al inicio al llegar al final, también durante la reproducción normal.

Marque **Comenzar más lento, luego acelere** para *Comenzar en* un por ciento del tempo escrito y ser *Más rápido* un paso *cada vez*, hasta el 100 por ciento. El cuadro Tempo se aplica nuevamente cuando el bucle está desactivado.

En **Espérame**, la música espera las notas del bucle en cada pasada. En **Mantener el tempo**, cada pasada se evalúa por separado y las marcas muestran la actual. Solo cuentan las notas del bucle.

## Lo que muestra la partitura mientras juegas

En **En la partitura** hay tres opciones independientes y recordadas:

- **Muestra lo que toqué, mientras una sombra** hace sonar cada nota que tocas en azul, en el tono y el momento en que la tocas, con una delgada barra azul debajo mientras mantienes presionada la tecla. Una nota tocada correctamente aparece rodeada por un círculo alrededor de la cabecera escrita, de modo que usted también la ve; Se distinguen las notas tempranas, tardías y equivocadas. Las teclas presionadas durante una cuenta atrás no dejan sombra.
- **Hacer que la nota actual pulse** hace que la nota en el cursor se hinche y se encoja una vez. En Espérame, el acorde que espera la música respira hasta que lo tocas.
- **Mostrar longitudes de notas como compases** dibuja después de cada nota un compás mientras dura la nota, como un rollo de piano, coloreado según cómo lo tocas.

## Como un juego de ritmo

Para sentir un juego de ritmo, elija **Seguir** en la pestaña Ver de la cinta (o *Ver ▸ Seguir el cursor en una línea*): la pieza se convierte en una línea interminable en el centro de la vista, la clave, la clave y el tiempo permanecen en la izquierda, y las barras se deslizan hacia un cursor que permanece quieto. Con el cursor **Punto que rebota** (*Opciones ▸ Práctica ▸ Estilo de cursor*) una bola aterriza en cada nota en el momento debido. El estilo del cursor (una barra, un punto, un punto que rebota o un emoji) se aplica en el momento en que se elige, cuando se reproduce la partitura y cuando practicas.

*Opciones ▸ Práctica* también elige los **efectos**. **Pulsar la cabeza de la nota** hace que la nota en el cursor se hinche, como lo hace el interruptor de pulso de arriba. Los demás estallan con cada nota que tocas: un halo en expansión, un aura brillante, chispas voladoras, estrellas titilantes, corazones flotantes o **fuegos artificiales** (chispas que se disparan, forman un arco y caen), solos o juntos. El halo y el aura dicen cómo fue la nota: verde cuando fue correcta y en el tiempo, ámbar cuando fue correcta pero temprano o tarde. Las chispas, estrellas, corazones y fuegos artificiales brillan en todos los colores. Una nota equivocada o perdida no explota y su color en la partitura dice lo que sucedió.

## Graba una carrera y mírala de nuevo

Marque **Grabar esta carrera** arriba de *Comenzar a practicar*, luego practique como de costumbre. Cuando termina la carrera, se guarda, si jugaste algo. Reiniciar una ejecución descarta la grabación inacabada. Una grabación deja de crecer después de 30 minutos.

**Grabaciones…** abre las ejecuciones guardadas:

- Elige una a la izquierda. **Cambiar nombre…** le da un nombre; **Eliminar** la quita del equipo.
- **Reproducir** ejecuta la partitura tal como se ejecutó: el cursor, el color de cada nota tal como fue juzgada, las notas que tocó como sombras y los efectos que eligió. Arrastre el control deslizante a cualquier momento.
- La lista debajo de la partitura contiene cada nota adelantada, tardía, incorrecta o perdida, con su tiempo y compás. Haga clic en uno para ir al segundo anterior.
- Se oyen los demás pentagramas y el metrónomo mientras suenan. Con el micrófono escuchas tu propia grabación; con un teclado, las notas que tocaste, en el sonido del programa.
- **Exportar audio…** escribe esa mezcla como WAV o MP3. **Exportar vídeo…** escribe un MP4 de la partitura actual con el sonido. Requiere [ffmpeg](https://ffmpeg.org/) instalado y disponible en `PATH`; Euterpes no lo descarga y el botón permanece desactivado sin él.

Cada grabación es una carpeta en `Documents\Euterpes\Recordings\<piece>`, que contiene `take.json` (el texto de la partitura tal cual, las notas, las marcas) y, con el micrófono, `microphone.wav`.

## Qué practicar a continuación

Cada ejecución finalizada se suma a un pequeño historial de dónde salieron mal las notas. El panel lo convierte en hasta tres sugerencias: una mano y compases que siguen saliendo mal (con un botón **Recorrer estos compases**), una parte que sale mal con mucha más frecuencia que las demás (practícala primero por separado), una tendencia a tocar antes o después del tiempo (practica con el metrónomo), o un tipo de nota que sale mal más que el resto: saltos de sexta o más, notas con alteraciones, ritmos punteados o sincopados, pasajes rápidos, notas en líneas adicionales, acordes o una armadura.

Las notas tempranas y tardías no se cuentan como errores, solo las incorrectas y omitidas;
se cuentan por separado para saber si tiendes a adelantarte o a retrasarte (al menos
5 notas tempranas o tardías, una cuarta parte de las tocadas). Un solo desliz no es un
patrón: un tipo de nota necesita al menos 8 intentos y 3 errores, y un compás debe haber
salido mal en dos ejecuciones. Hasta que haya suficiente, el panel dice "Sigue
practicando y aquí aparecerán sugerencias".

Sólo se llevan los recuentos: nunca las notas que tocaste ni el nombre de la pieza (una pieza se distingue por un hash de sus notas). Los viejos recuentos se desvanecen y no se recuerdan más de 200 piezas. Los recuentos están en `practice-progress.json` en la carpeta de datos local. **Olvidar mi historial** elimina el archivo.
