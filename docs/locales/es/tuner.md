# El afinador

Abre **Afinador** (**Ctrl+3**).

![La página Afinador](../../../website/assets/screenshots/tuner-light.png)

## Afinar con la aguja

El afinador consiste en un solo dial. Su anillo exterior es una rueda de notas: la nota situada en el visor superior es la nota de referencia, y las notas a un semitono de distancia aparecen a 45°, de modo que la siguiente queda a la vista. Gira la rueda arrastrando el anillo, haciendo clic en una nota junto al visor, con las teclas de flecha (izquierda y derecha cambian un semitono; arriba y abajo, una octava) o con los botones redondos laterales: *‹‹* baja una octava, *‹* baja un semitono, *›* sube un semitono y *››* sube una octava. Cada nota muestra su nombre y octava junto con su enarmonía: *C4 / B♯3*, *C♯4 / D♭4*. Los nombres siguen *Opciones ▸ General ▸ Nombres de las notas*: con solfeo se muestran Do, Re, Mi, etc., y con letras alemanas B natural es H (y B es B♭). Dentro de la rueda, la aguja indica los cents y el botón redondo **Escuchar** aparece en el centro.

Pulsa **Escuchar** y toca una nota cada vez. El afinador muestra:

- el **nombre de la nota** en el medio,
- una **aguja** en un arco de −50 a +50 cents: se inclina a la izquierda cuando el sonido está bajo y a la derecha cuando está alto,
- la desviación en **cents**, expresada como un número.

A menos de 5 cents de la nota, la aguja entra en la zona verde y el instrumento está afinado. Pulsa **Dejar de escuchar** cuando termines.

El afinador usa el micrófono solo mientras **Escuchar** está activado; lo analiza de inmediato y nunca lo almacena. Si el micrófono está silenciado, la barra inferior lo indica; haz clic en el micrófono que hay en ella para permitir la escucha.

## Afinar de oído: el tono de referencia

**Tono largo** hace sonar la nota de la rueda, mantenida, con el La4 que hayas fijado; pulsa **Detener el tono** para terminarlo. **Hacer sonar** la hace sonar una vez y deja que se extinga. Los dos botones tienen el mismo ancho.

**Afinación de.** La lista elige lo que vas a afinar: *Cualquier nota* afina cualquier cosa que toques, con la rueda. *Guitarra*, *Bajo eléctrico*, *Ukelele*, *Violín*, *Viola* y *Violonchelo* muestran sus cuerdas al aire en afinación estándar; al elegir una cuerda, Euterpes selecciona su nota y gira la rueda hasta ella.

**Hacer sonar** hace sonar la nota una vez y deja que se extinga, como una cuerda pulsada o percutida: con el sonido elegido en *Instrumento (soundfont)*, si lo hay; si no, con el sonido propio del instrumento si tu soundfont lo tiene; y si no, como un tono sencillo.

**Instrumento.** La lista bajo **Instrumento (soundfont)** da su sonido al tono mantenido: el tono de afinación sencillo o un instrumento de tu soundfont que mantenga su sonido (órganos, cuerdas frotadas, vientos o pads). Un piano, una guitarra o una campana se extinguen, así que solo se ofrecen con **Hacer sonar**. Al elegir violín, viola o violonchelo, también se elige su sonido para el tono. Un tono que esté sonando continúa con el nuevo sonido. Sin soundfont, la lista solo ofrece el tono de afinación sencillo; añade uno en *Opciones ▸ Sonido* ([Tus propios soundfonts](soundfonts.md)) o elige uno en el instalador.

## Nota objetivo

Marca **Definir como nota objetivo** para bloquear la rueda en la nota mostrada: arrastrarla y las teclas de flecha dejan de girarla, mientras que los botones redondos mueven la propia nota objetivo, y la aguja mide la distancia respecto de esa nota o cuerda, en vez de la nota más cercana. La banda verde cubre 5 cents a cada lado de la referencia. Al desmarcarla, la rueda gira hacia la nota que tocas y la aguja muestra su desviación. Es útil para afinar una cuerda muy desafinada: ves cuánto falta para alcanzar la afinación, en lugar del nombre de otra nota.

## La altura de referencia

**La4 =** fija la frecuencia del La situado sobre el Do central, entre 400 y 480 Hz. Nombra la nota como lo hace *Nombres de las notas* (*La4 =* en solfeo, *A4 =* con letras). El valor predeterminado es 440 Hz. Usa 415 Hz para muchos conjuntos barrocos. El tono y la aguja se adaptan a este valor.

## Mientras afinas

**Evolución de la afinación** representa la desviación en cents durante toda la sesión, desde el inicio a la izquierda hasta el momento actual a la derecha, con el tiempo debajo. Así, una deriva lenta, como la de una flauta que sube de afinación al calentarse, aparece como una pendiente sin importar cuánto dure la sesión. Bajo el gráfico, un resumen indica la duración, el porcentaje de tiempo afinado, si la nota tiende a bajar o subir y a cuántos cents por minuto. El resumen cuenta todas las lecturas, no solo los últimos minutos. Las desviaciones mayores de 50 cents, como cuando una cuerda aún está lejos de la nota en modo fijo, no cuentan como afinación.

Cuando dejas de escuchar, el resumen permanece como *Última sesión* hasta que vuelves a escuchar. No se guarda nada sobre tu afinación: ni el historial ni siquiera los valores numéricos.
