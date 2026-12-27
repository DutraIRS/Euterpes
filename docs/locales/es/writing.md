# Escribir música

Una partitura en Euterpes es un archivo de texto LilyPond `.ly`. Lo escribes de dos maneras, una al lado de la otra en la página **Escribir**: en el texto y en el pentagrama. Ambas cambian el mismo texto, así que puedes alternar cuando quieras.

![La página Escribir](../../../website/assets/screenshots/write-light.png)

## El texto es la verdad

Euterpes nunca guarda una copia aparte de la música para volver a escribirla en el archivo. Cuando haces clic o arrastras en el pentagrama, el programa calcula un pequeño cambio en el texto y lo aplica, como si lo hubieras tecleado. Todo lo demás en el archivo permanece exactamente como lo escribiste: comentarios, espacios, comandos que Euterpes no conoce. Las anotaciones a mano alzada y de texto son una excepción: se guardan en un archivo lateral separado.

Esto también significa que **Ctrl+Z** deshace una edición en el pentagrama como cualquier cosa tecleada, un paso por cada acción. Las flechas **Deshacer** y **Rehacer** están en el extremo izquierdo de la cinta, antes de sus pestañas, al lado de Nuevo, Abrir y Guardar, así que están ahí sea cual sea la pestaña abierta; aparecen atenuadas mientras no hay nada que deshacer o rehacer. Deja el ratón sobre una para leer qué paso da; la barra inferior dice qué se deshizo o se rehízo. Lo que tecleas justo después de una edición en el pentagrama es un paso aparte.

## Una partitura nueva

*Archivo ▸ Nuevo* (**Ctrl+N**) ofrece una partitura vacía, o una **como la que está abierta**: los mismos pentagramas, instrumentos, claves, armadura y compás, con tantos compases como pidas y un silencio en cada uno.

## Escribir en el texto

Escribe LilyPond. Una partitura mínima:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Deja de escribir un momento y el pentagrama se actualiza. La barra inferior reproduce la música que ves.

**Problemas.** Lo que Euterpes no puede leer aparece subrayado en el texto. Pasa el ratón por encima para ver el motivo. Un indicador en la barra inferior cuenta los problemas; haz clic para ir al siguiente, o mantén pulsada **Mayús** y haz clic para ir al anterior. Una ventana dice qué está mal ahí y también tiene *Problema anterior* y *Problema siguiente*. Un problema no impide mostrar ni reproducir el resto. Los elementos que el lector conserva pero no dibuja no son problemas. [Texto de la partitura](score-text.md) enumera lo que se entiende.

**Texto y pentagrama juntos.** Pulsa una nota del pentagrama y se selecciona su texto. Mueve el cursor de texto y su nota se resalta. Lo que una edición en el pentagrama cambió en el texto queda coloreado hasta que haces otra cosa.

**Buscar palabras y compases.** **Ctrl+F** abre bajo el texto una barra que busca palabras en él, y la partitura muestra cada lugar; **F3** va al siguiente y **Mayús+F3** al anterior. **Ctrl+H** además las reemplaza, una o todas; todas juntas son un solo paso para Deshacer. **Ctrl+G** pide el número de un compás y va allí, en el texto y en la partitura. Los tres están en el menú *Editar*.

**Ocultar el texto.** **Ctrl+T**, la lengüeta del divisor junto al texto o **Texto** en la pestaña Vista deslizan el texto hacia la izquierda y lo traen de vuelta, con el ancho en que lo dejaste. *Ver ▸ Mostrar el texto* hace lo mismo. Arrastra el divisor para ensanchar o estrechar el texto. El tamaño del texto se ajusta en *Opciones ▸ Apariencia ▸ Tamaño del texto del editor*.

## Escribir en el pentagrama

### Lectura y Editar

Una pieza se abre en **Lectura**: nada de lo que hagas en el pentagrama la cambia, ni un clic, ni un arrastre, ni una
tecla. Un clic en una nota mueve el punto donde empieza la reproducción, para que puedas escuchar desde ahí. Pulsa **E**, o
*Editar* en el grupo **Ratón**, a la izquierda de la cinta, para pasar a **Editar**, donde los clics seleccionan y la paleta, las teclas y los
arrastres cambian la partitura; pulsa **E** de nuevo (o *Vista*) para volver a Lectura. Ese grupo
está ahí en todas las pestañas. En Editar, un clic nunca mueve el cursor de reproducción,
así que nunca estorba. En Lectura, un cambio que intentes muestra «Pulsa E para cambiar la partitura» en una
pequeña etiqueta donde hiciste clic y en la barra inferior; pulsar una herramienta que se arma (una marca, una alteración, una
duración, Mover o un modo de compás) pasa a Editar y la arma allí.

La barra inferior dice siempre qué hace ahora un clic en la partitura: Lectura o Editar, la herramienta en mano, o
a qué nota espera todavía una ligadura de expresión.

En Editar, deja el ratón sobre una nota para leer su nombre, su compás y su tiempo («D5 · compás 14, tiempo 2»).
*Opciones ▸ Accesibilidad ▸ Bajo el ratón* lo desactiva.

**Haz clic derecho** en la partitura, o pulsa la tecla **Menú**, para ver lo que se puede hacer ahí: reproducir desde aquí,
repetir en bucle desde este compás o hasta él; en Lectura, también practicar la pieza, y en Editar, transponer, escribir palabras,
convertir en silencio o duplicar. Mientras tienes una herramienta en mano, un clic derecho la suelta.

### Seleccionar

- Pulsa una nota o un silencio para seleccionarlo. Un clic en una nota también la hace sonar.
- Arrastra un rectángulo sobre el pentagrama para seleccionar todo lo que toca.
- **Mayús** o **Ctrl** y clic añade una nota a la selección o la quita.
- **Ctrl+A** selecciona todas las notas y silencios (*Editar ▸ Seleccionar todas las notas*).
- Pulsa en el pentagrama vacío, sin ningún valor de nota elegido en la paleta, para anular la selección.

**Dónde empieza la reproducción.** En **Lectura**, mientras la música está detenida o en pausa, un clic en una nota o en el pentagrama vacío lleva allí el cursor de reproducción, y Reproducir empieza desde ahí. En **Editar** los clics seleccionan y dejan el cursor donde está; lo mueven *Reproducir desde aquí*, en el menú de un clic derecho, y la [franja sobre la barra inferior](playback.md#reproducir-una-partitura). El puntero muestra lo que hará un clic: una cruz donde escribe una nota, la flecha normal en cualquier otro sitio (sobre una nota, selecciona; en el pentagrama vacío, mueve el cursor de reproducción en Lectura). El cursor de texto es para el texto que tecleas, nunca para el pentagrama.

### Mover

- Con la herramienta **Mover** activa (la mano del grupo **Ratón**), pulsa sobre una nota y arrástrala hacia arriba o abajo. Avanza paso a paso por el pentagrama; al soltarla cambia la altura en el texto. Con varias notas seleccionadas, arrastra una de ellas para moverlas todas.
- **Arriba** y **Abajo** mueven la selección un paso. **Ctrl+Arriba** y **Ctrl+Abajo** la mueven una octava.
- Arrastra una nota **horizontalmente** a otro instante de su voz y hacia arriba o abajo en el
  mismo movimiento para cambiar su altura. Si forma parte de varias notas seleccionadas que se
  suceden, se mueven juntas: ocupan el lugar de la nota o silencio de igual duración, y su
  posición anterior se convierte en un silencio para que el compás siga completo. Un Deshacer
  revierte el cambio. Un movimiento en el tiempo necesita un arrastre horizontal superior al
  ancho de una nota; uno principalmente hacia arriba o abajo solo cambia la altura.

### La paleta

La paleta se encuentra encima del pentagrama, en las pestañas de la cinta:

- **Escribir**: modo del ratón, compases, anotaciones, portapapeles y palabras (letra).
- **Notas**: valores de nota, silencios y alteraciones (en Android permanecen en Escribir).
- **Marcas**: todo lo que se escribe sobre las notas para tocarlo y leerlo: articulaciones, ornamentos, dinámicas, cuerdas y vientos, digitación, octava, expresión, tempo, repeticiones y pedales.
- **Partitura**: cómo está organizada la pieza: clave, tonalidad, compás y títulos.
- **Instrumentos**: añade el pentagrama de un instrumento, comprueba registros, extrae una parte y transpón.
- **Vista**: zoom, cómo se muestra la partitura, las páginas y el texto.

Nuevo, Abrir, Guardar, Deshacer y Rehacer están en el extremo izquierdo, antes de las pestañas, e Importar, Grabar y Exportar en el extremo derecho, en todas las pestañas. **Cortar**, **Copiar**, **Pegar**, **Duplicar**, **Eliminar** y **Transponer** están después de Deshacer y Rehacer, atenuados mientras no hay ninguna nota seleccionada. En una ventana estrecha, Importar, Grabar y Exportar muestran solo sus iconos, y esos seis ceden su sitio a las pestañas; el menú *Editar* también los tiene.

### Anotaciones

En la pestaña **Escribir**, elige **Mano alzada** en **Anotaciones** y arrastra para dibujar,
o elige **Bloque de texto** y haz clic para introducir varias líneas. Los bloques de texto se
ajustan al borde derecho de la página. **Bloque LaTeX** acepta un fragmento de texto LaTeX,
incluidas fórmulas como `$x^2$`; para crear o editar uno hace falta un programa LaTeX: el
indicado en Opciones (General ▸ LaTeX) o, si no, `pdflatex` o `xelatex` si están instalados. Sin ninguno, Euterpes en Windows ofrece descargar uno pequeño (Tectonic), solo si dices que sí; la primera vez, este trae de internet los paquetes TeX que necesita el bloque. Armar aquí una herramienta pasa de Lectura a Editar, y Deshacer retira una marca. Selecciona **Mover anot.** para arrastrar una marca, haz doble clic en un bloque de
texto o LaTeX para editarlo, o selecciónalo y pulsa Supr para eliminarlo. Haz clic con el botón
derecho o pulsa Esc para desactivar la herramienta.

Elige **Mano alzada** para activar en **Escribir ▸ Anotaciones** los controles de color,
grosor (en espacios de pentagrama) y opacidad de la pluma. El grosor predeterminado es 0,2;
las flechas cambian el grosor en 0,1 y la opacidad en un 10 %. Cada trazo conserva sus propios
ajustes, también en las exportaciones dibujadas.

**Tinta a texto**, que aparece bajo el color del lápiz mientras **Mano alzada** está elegida, lee todo lo que escribiste desde que elegiste el lápiz, y las palabras se muestran para que las corrijas; **Aceptar** las pone como bloque de texto donde estaba la escritura, **Cancelar** la deja como está, y un Deshacer devuelve los trazos. La lectura se hace en tu ordenador, con el lector de palabras que trae Euterpes. Lee letras latinas y griegas, chino y japonés; no cirílico, árabe ni coreano.

**Texto en la nota** y **Emoji en la nota**, en el mismo grupo, añaden marcas sobre una
nota, en vez de colocar bloques de anotación libremente en la página.

En Android, usa **Escribir ▸ Anotaciones** para dibujar o colocar un bloque de texto o LaTeX. Elige
**Mover anotaciones** para seleccionar y arrastrar una marca; usa los controles de edición y
eliminación para la marca seleccionada. El cuadro **Pluma** fija el color, el grosor y la
opacidad. Un teléfono no tiene programa LaTeX, así que dibuja él mismo el bloque LaTeX: las
fórmulas (`$…$`, `$$…$$`, `\[…\]`, `equation`, `align`, `gather`) como MathML con la vista web del
teléfono, y las palabras con las órdenes de texto habituales (`\textbf`, `\emph`, tamaños, acentos,
`\\`, listas). Lo demás se rechaza diciendo qué era, para que lo corrijas. El bloque se guarda como
una imagen del mismo tamaño que la del escritorio, así que se ve igual en ambos; las fórmulas pueden
verse algo distintas de las de TeX.

Las anotaciones se guardan por separado junto a la partitura como
`<score filename>.annotations.json`; mantén ambos archivos juntos. No son
texto LilyPond ni participan en el Deshacer del texto de la partitura. Consulta las
[exportaciones](import-export.md#exportar) para saber qué formatos las incluyen. En el escritorio,
una marca sigue junto a la nota más cercana a ella cuando se añade o se quita música antes de esa
nota.

Pulsa un símbolo para armarlo; luego pulsa las notas a las que vaya, o arrástralo sobre una nota. Aplicar de nuevo la misma marca, palabra, emoji o letra de ensayo la quita. Una alteración cambia solo la nota del acorde que pulsas. **Letra** y **Acorde** funcionan igual: pulsa el botón, después una nota, y escribe. Puedes soltar una armadura, una clave o una indicación de compás en cualquier punto de un compás.

| Grupo | Símbolos |
|---|---|
| Valores de nota | redonda, blanca, negra, corchea, semicorchea y fusa (teclas 1 a 6) |
| Puntillo | puntillo (.), en el grupo *Nota* tras los valores: alarga la nota la mitad de su valor |
| Silencios | un silencio de la misma duración (Supr); silencios de redonda, blanca, negra, corchea, semicorchea y fusa, que convierten la selección en el valor elegido |
| Alteraciones | sostenido (+), bemol (-), becuadro (=), doble sostenido y doble bemol; la alteración impresa de todos modos (!), o entre paréntesis como cortesía (?). Un becuadro en una nota que no tiene alteración imprime un becuadro de recordatorio. |
| Articulaciones | legato: una ligadura de expresión desde la primera nota que pulsas hasta la última (sobre notas que ya tienen una ligadura, una ligadura de fraseo, `\(` … `\)`); staccato, staccatissimo, acento, tenuto, marcato, portato; calderón, corto y largo |
| Ornamentos | trino, mordente, mordente con apoyo, grupeto, arpegio y cesura. La reproducción interpreta las notas de los ornamentos. Un grupeto escrito con alteraciones se dibuja con ellas. |
| Línea de trino | **tr~** toma una primera nota y una última (pulsa primero la primera y luego la última): *tr* sobre la primera y una línea ondulada hasta la última. |
| Cuerdas y vientos | arco abajo, arco arriba, armónico, pizzicato Bartók, tapada, abierta y marca de respiración |
| Octava | 8va y 8vb: pulsa la primera nota y luego la última. Las notas suenan igual que antes y se imprimen una octava desplazadas; lo mismo otra vez sobre las mismas notas quita el signo. |
| Dinámicas | de ppp a fff, sfz y fp; crescendo y decrescendo, como reguladores o como *cresc.* y *dim.* con una línea discontinua. La reproducción los sigue. Con varias notas seleccionadas, un regulador va desde la primera hasta la última. Para *p* < *f*: selecciona las notas, elige crescendo, luego pulsa la primera nota y elige *p*, y la última y elige *f*. |
| Expresión | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, en cursiva en la nota seleccionada; **Texto en la nota**, la *T* de Anotaciones, escribe cualquier otra palabra; su cuadro, al igual que el cuadro Títulos, tiene un botón **☺** que abre una cuadrícula de símbolos y emoji (signos musicales, flechas, matemáticas y griego, letras acentuadas, emoji) que se insertan en el texto con un clic |
| Tempo | una indicación de tempo en la nota seleccionada: una palabra (Allegro, Andante… o una propia), negras por minuto o ambas, escrito `\tempo "Allegro" 4 = 132`; al elegir una palabra se ofrece su velocidad habitual. También *rit.*, *accel.* y *a tempo*, en cursiva. |
| Repeticiones | repetir compases, y repetición con dos finales: se arman como una ligadura de expresión; pulsa la nota donde empieza la repetición y luego la nota donde termina (con dos finales, el compás de esa última nota es el primer final y el compás siguiente, el segundo); segno; coda; *D.C. al Fine*, *D.S. al Coda* y *Fine* en la nota seleccionada |
| Pedales | pisar el pedal de resonancia (*Ped.*), soltarlo (✱) o cambiarlo (soltarlo y pisarlo de nuevo) en la nota seleccionada; lo mismo otra vez lo quita. Las notas siguen sonando hasta que se suelta el pedal, y el pedal de un piano sostiene las dos manos. El pedal **sostenuto** (*Sost. Ped.*, y su liberación) mantiene solo las notas que ya suenan cuando se pisa. **Una corda** y **tre corde** pisan y sueltan el pedal una corda: las notas tocadas con él suenan más suaves. Cada pedal es independiente: poner uno no afecta a los demás. La herramienta de línea de pedal dibuja el pedal como una línea desde la primera nota que pulses hasta la última. |
| Trémolo de dos notas | **a~b** toma dos notas de igual duración que se suceden (pulsa la primera y luego la segunda) y las escribe como un trémolo entre ellas, `\repeat tremolo`; las mismas dos notas otra vez lo eliminan. Se dibuja como una sola indicación y suena como las dos notas por turno. Si en cambio pulsas la última nota de una serie más larga, la serie se toma de dos en dos, un trémolo por cada par, como escriben las partes de cuerda un trémolo que avanza. |
| Segunda voz | **2nd** convierte el compás de la nota que pulsas en dos voces: el compás queda como estaba y una segunda voz, con plicas hacia abajo, contiene un silencio; pulsa este silencio para escribir notas en ella. |
| Tresillos y apoyaturas | **Tresillo** divide una nota en un tresillo de la misma duración. Las dos herramientas de apoyatura escriben una antes de una nota, un paso por encima de ella. |
| Digitación | números del 0 al 5 encima de una nota, puestos desde el grupo Digitación de la pestaña Marcas en la nota pulsada; se intercambian mediante MusicXML |
| Glissando | una línea de una nota a la siguiente, interpretada deslizando entre los semitonos intermedios; se añade desde la pestaña Marcas |
| Trémolo | trazos sobre la plica, interpretados repitiendo la nota; desde la pestaña Marcas puede ser de corchea, semicorchea o fusa. Un trémolo entre dos notas es el trémolo de dos notas anterior. |
| Cesura y respiración | la cesura se dibuja atravesando la línea superior y se oye como un tiempo de silencio; la marca de respiración se oye como una breve interrupción antes de la nota siguiente. Ambas están en la pestaña Marcas. |
| Barras de compás | doble barra y barra final, escritas al final del compás de la nota pulsada |
| Claves | de sol, de do en 4ª línea (tenor), de fa, de do en 3ª línea (contralto) |
| Compases | 2/4, 3/4, 4/4, 6/8, 5/4, 7/8, y *Otro compás…* para cualquier otro, como 3+2/8 |

Al elegir un valor de nota, las notas seleccionadas cambian a ese valor y **las notas nuevas obtienen ese valor**.

### Escribir notas nuevas

- Con un valor de nota elegido, pulsa un lugar vacío del pentagrama: se escribe una nota allí, en un silencio o después de la última nota. Por encima o por debajo del pentagrama, las líneas adicionales que necesitaría la nota se dibujan tenues bajo el puntero, para que veas dónde caerá antes de hacer clic.
- Pulsa de **A** a **G** para añadir esa nota después de la selección, con el valor elegido.
- Suelta un valor de nota de la paleta sobre el pentagrama para escribir una nota donde lo sueltes.

### Editar varias notas

Selecciona y luego:

| Para | Haz |
|---|---|
| Copiar, cortar, pegar | **Ctrl+C**, **Ctrl+X**, **Ctrl+V**. Las notas se pegan después de la nota que tengas seleccionada. |
| Duplicar | **Ctrl+D** pega una copia justo después de la selección. |
| Eliminar | **Supr** o **Borrar** (la tecla de retroceso) convierte las notas en silencios. |
| Transponer | *Editar ▸ Transponer…* (**Ctrl+Mayús+T**), por un intervalo, hacia arriba o hacia abajo, o *A una tonalidad*, para las notas seleccionadas o toda la partitura. |
| Títulos | *Partitura ▸ Títulos*, o doble clic en los títulos de la cabecera de la página: dedicatoria, título, subtítulo, compositor y número de catálogo (*Op.*, *BWV*), escritos en `\header`. Una imagen sobre el nombre del compositor se conserva. Un Deshacer revierte el cambio. |

Cada una es un paso para Deshacer, y ninguna nota fuera de la selección cambia.

Todas están también en el menú *Editar*.

## Compases enteros

Arma una herramienta **Compás** (*Escribir ▸ Compases*): **Todos los pentagramas**, o **Este pentagrama** para mover solo la música de un pentagrama. Aparece un **⊕** encima de cada barra de compás (sobre cada pentagrama con *Este pentagrama*): púlsalo para escribir allí un compás vacío. **Arrastra** un compás sobre otro para moverlo a ese lugar. Pulsa un compás para elegirlo; **Mayús** y un clic en otro compás eligen todos los compases intermedios, y arrastrar uno de ellos los mueve todos. Luego usa *Acciones de compás* debajo de las dos herramientas, o las teclas:

| Para | Haz |
|---|---|
| Insertar un compás vacío antes | **Ins** |
| Añadir un compás vacío al final | *Acciones de compás ▸ Añadir un compás vacío al final* |
| Duplicarlo | **Ctrl+D** |
| Eliminarlo | **Supr** |
| Vaciarlo dejando silencios | *Acciones de compás ▸ Vaciar: silencios* |
| Moverlo antes o después | **Alt+Izquierda**, **Alt+Derecha** |

En un solo pentagrama, insertar, duplicar o eliminar un compás desplaza la música posterior de ese pentagrama, y los silencios completan el final del pentagrama que quede corto. Los signos escritos entre compases, como un cambio de tonalidad o un signo de repetición, se quedan donde están cuando los compases se mueven. Cada operación es un Deshacer.

Cada cambio se comprueba: si después cada compás de cada pentagrama no contiene exactamente sus notas, no se cambia nada y la barra inferior lo indica. Esto ocurre con música escrita de formas poco habituales, como voces que cruzan barras de compás o `\parallelMusic`, y cuando un movimiento pondría un compás en el lugar de otro de distinta duración. Cambia esos compases en el texto.

## Tonalidades, compases y claves

Arrastra una clave o una indicación de compás desde la paleta a una nota para poner `\clef` o `\time` antes de ella. Para una nueva tonalidad, elige una en el grupo **Tonalidad** de la pestaña Partitura y pulsa una nota (siete tonalidades comunes, u *Otra tonalidad…* para las treinta); se escribe como `\key d \major` al inicio de ese compás. Un cambio de tonalidad o de compás se aplica a todos los pentagramas de la partitura, y el pentagrama de un instrumento transpositor recibe la armadura que lee (re mayor en sonido real es mi mayor para un clarinete en si bemol); una clave solo cambia su propio pentagrama. Añade pentagramas completos de instrumentos con **Añadir instrumento** de la pestaña Instrumentos ([Composición](composition.md)).

## Reproducir mientras escribes

Reproduce en cualquier momento: **Espacio** mientras trabajas en la partitura, **Ctrl+Espacio** en cualquier sitio, también en el texto. Los pentagramas sin ninguna nota en una línea se omiten en esa línea, como pide el preludio de Rachmaninoff, y los clics siguen encontrando el pentagrama correcto.

Las líneas de la partitura se espacian según lo que se dibuja: si las notas, marcas o
palabras de un pentagrama tocan las del pentagrama inferior, la línea se vuelve a dibujar
con espacio entre ellos. El nombre de un instrumento aparece a la izquierda de la primera
línea y su nombre corto, si el archivo lo da, a la izquierda de las siguientes, sin invadir las llaves; un nombre de varias palabras pasa a dos líneas cuando así
su columna es más estrecha. Una palabra que cruzaría una ligadura de expresión se aparta
de ella, y una indicación de octava sobre varias voces de un pentagrama se dibuja una
sola vez.

## Las páginas de la partitura

La partitura puede mostrar una página cada vez (**Ver ▸ Mostrar una página cada vez**, Ctrl+Mayús+P), pasando las páginas con **Ctrl+Izquierda** y **Ctrl+Derecha**, junto a las flechas de página encima de la partitura, o seguir el cursor por una sola línea de música. Una página es una hoja de papel: *Opciones ▸ Vista de la partitura ▸ Papel* lo elige (A3, A4, A5, Letter, Legal o Tabloid, o una hoja medida por ti en milímetros, en vertical u horizontal), y las páginas se cortan en las barras de compás para que una línea de música nunca quede partida en dos. El papel es A4 con márgenes de 2 cm hasta que elijas otro; *Ajustar a la ventana* da a las páginas el tamaño de la ventana.

*Ver ▸ Ajustar al ancho* (**Ctrl+0**) amplía o reduce hasta que las líneas de una página llenan la ventana de lado a lado, con los márgenes de la página fuera de la vista. **Ctrl** y la rueda también amplían y reducen, y la nota bajo el puntero se queda donde está.

La página en pantalla es una vista previa de la impresión: *Exportar como PDF* dispone sus páginas en el mismo papel, al mismo tamaño con que las imprimiría una impresora.

## Grabado con calidad de impresión

El pentagrama que editas es el dibujo rápido del propio Euterpes. Si [LilyPond](https://lilypond.org/) está instalado, *Exportar* también ofrece PDF, PNG y SVG dibujados por LilyPond, y una vista previa de impresión. LilyPond se busca en los lugares habituales; si no se encuentra, indica en Opciones dónde está. Cuando LilyPond no puede dibujar una partitura, una ventana muestra lo que dijo, con un botón **Ir a la línea**. Consulta [Grabado LilyPond](lilypond.md).

## Seguridad

Los archivos LilyPond pueden contener programas (Scheme). El lector propio de Euterpes no los ejecuta, pero LilyPond sí lo hace cuando dibuja. No dibujes con LilyPond una partitura de alguien en quien no confías a menos que la hayas leído.
