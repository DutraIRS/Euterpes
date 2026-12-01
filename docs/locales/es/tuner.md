# El sintonizador

Abra **Sintonizador** (**Ctrl+3**).

![La página del sintonizador](../website/assets/screenshots/tuner-light.png)

## Sintonizar por aguja

El sintonizador es de un solo dial. Su anillo exterior es una rueda de notas: la nota en la visera en la parte superior es la que se debe afinar, y las notas de un semitono a cada lado se ubican a 45°, por lo que la siguiente está a la vista. Gírelo arrastrando el anillo, haciendo clic en una nota al lado de la visera, con las teclas de flecha (izquierda y derecha un semitono, arriba y abajo una octava), o con los botones redondos a los lados: *‹‹* bajar una octava, *‹* bajar un semitono, *›* subir un semitono, *››* subir una octava. Cada nota muestra su nombre y octava con su otra ortografía: *C4 / B♯3*, *C♯4 / D♭4*. En solfeo los nombres están en solfeo. Dentro de la rueda, la aguja muestra los centavos y el botón redondo **Escuchar** se encuentra en el medio.

Presiona **Escuchar** y toca una nota a la vez. El sintonizador muestra:

- el **nombre de la nota** en el medio,
- una **aguja** en un arco de menos 50 a más 50 centavos: se inclina hacia la izquierda cuando está plana y hacia la derecha cuando está afilada,
- los **céntimos** de descuento, como un número.

A 5 centavos de la nota, la aguja está en la zona verde y estás afinado. Presione **Dejar de escuchar** cuando haya terminado.

El sintonizador escucha el micrófono. Lo abre sólo mientras Escuchar está activado; lo que escucha se analiza de inmediato y nunca se almacena. Si el micrófono está silenciado en la barra inferior, el botón lo dice; haga clic en él para permitir la escucha.

## Sintonizar de oído: el tono

**Tono largo** suena la nota en la rueda, mantenida en el A4 que configuraste; presione **Detener tono** para end. **Golpea** lo suena una vez y lo deja morir. Los dos botones tienen el mismo ancho.

**Afinar para.** La lista elige lo que afinas: *Cualquier nota* afina lo que toques, con la rueda. *Guitarra*, *Bajo*, *Ukelele*, *Violín*, *Viola* y *Cello* enumeran sus cuerdas al aire en afinación estándar; Elige una cuerda y su nota se elige por ti, y la rueda gira hacia ella.

**Golpe** hace sonar la nota una vez y la deja morir, como lo hace una cuerda pulsada o golpeada: en el sonido elegido en *Instrumento* cuando lo hay, de lo contrario, el sonido propio del instrumento cuando tu soundfont lo tiene, de lo contrario, como un tono simple.

**Instrumento.** La lista después de **Instrumento** le da su sonido al tono retenido: el tono de afinación simple o un instrumento de su soundfont que retiene su sonido (órganos, cuerdas frotadas, instrumentos de viento, pads). Un piano, una guitarra o una campana se apagan, por lo que se ofrecen únicamente a través de **Strike**. Al elegir el violín, la viola o el violonchelo también se elige su sonido por el tono. Un tono sostenido continúa en el nuevo sonido. Sin un soundfont, la caja sólo ofrece el tono de afinación sencillo; agregue uno en *Opciones ▸ Sonido* ([Su propio soundfonts](soundfonts.md)), o elija uno en el instalador.

## Nota de objetivo

Marque **Establecer como nota objetivo** y la rueda se bloquea en la nota que muestra: sus botones y diapositivas dejan de moverla, y la aguja mide qué tan lejos está de esa nota o cuerda, en lugar de la nota más cercana. La banda verde son 5 centavos a cada lado de la portería. Desmarque y la rueda gira hacia la nota que toca, y la aguja muestra los centavos de esa nota. Es la manera de afinar una cuerda que está muy alejada: ves cuánto girar la clavija, en lugar del nombre de una nota diferente.

## El tono de referencia

**A4 =** establece la frecuencia de La por encima del Do medio, de 400 a 480 Hz. El valor predeterminado es 440 Hz. Utilice 415 Hz para muchos conjuntos barrocos. El tono y la aguja lo siguen.

## Mientras sintonizas

**Esta sesión** registra los centavos de descuento durante toda la sesión, desde su inicio a la izquierda hasta ahora a la derecha, con el tiempo debajo, por lo que una deriva lenta (una flauta que se vuelve plana a medida que se calienta, por ejemplo) se muestra como una pendiente sin importar cuánto tiempo toques. Debajo del gráfico, la sesión en palabras: cuánto tiempo, la acción en sintonía, si se está estancando o se está volviendo aguda, y a cuántos centavos por minuto. El resumen cuenta cada lectura de la sesión, no sólo sus últimos minutos. Las lecturas con más de 50 centavos de diferencia, como cuando una cuerda aún está lejos de su nota en modo fijo, no cuentan como afinación.

Cuando dejas de escuchar, el resumen permanece como *Última sesión* hasta que vuelvas a escuchar. No se guarda nada sobre tu tuning: ni el historial, ni siquiera los números.
