# Escribir música

Una partitura en Euterpes es un archivo de texto LilyPond `.ly`. Lo escribes de dos maneras, una al lado de la otra en la página **Escribir**: en el texto y en el pentagrama. Ambos cambian el mismo texto, para que puedas cambiar cuando quieras.

![La página de escritura](../../../website/assets/screenshots/write-light.png)

## El texto es la verdad.

Euterpes nunca guarda una copia separada de la música que escribe en el archivo. Cuando haces clic o arrastras el pentagrama, el programa realiza un pequeño cambio en el texto y lo aplica, como si lo hubieras escrito. Todo lo demás en el archivo permanece exactamente como lo escribiste: comentarios, espacios, comandos que Euterpes no conoce. Las anotaciones a mano alzada y de texto son una excepción: se guardan en un archivo lateral separado.

Esto también significa que **Ctrl+Z** deshace una edición de pentagrama como cualquier escritura, un paso para cada acción. Las flechas **Deshacer** y **Rehacer** se encuentran justo después de las pestañas de la cinta, al lado de Nuevo, Abrir y Guardar, por lo que están allí sea cual sea la pestaña abierta; están atenuados y no hay nada que deshacer o rehacer.

## Escribiendo en el texto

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

**Problemas.** Lo que Euterpes no puede leer aparece subrayado. Pasa el ratón por encima para ver el motivo. Un indicador en la barra inferior cuenta los problemas; haz clic para ir al siguiente. Un problema no impide mostrar ni reproducir el resto. Los elementos que el lector conserva pero no dibuja no son problemas. [Texto de la partitura](score-text.md) enumera lo que se entiende.

**Texto y pentagrama juntos.** Haga clic en una nota del pentagrama y se seleccionará su texto. Mueva el cursor de texto y su nota se resalta.

**Ocultar el texto.** El botón a la izquierda de la barra de herramientas, **Ctrl+T**, o la cinta en el divisor desliza el texto hacia la izquierda y hacia atrás, en el ancho que lo dejaste. *Ver ▸ Mostrar el texto* hace lo mismo. El tamaño del texto se establece en Opciones.

## Escribir en el pentagrama

### Leer y editar

Una pieza se abre en **Leer**: nada de lo que hagas en el pentagrama la cambia: ni un clic, ni un arrastre, ni un
clave. Un clic en una nota se mueve donde comienza la reproducción, para que puedas escuchar desde allí. Presione **E** o el
botón de lápiz al lado de Deshacer para cambiar a **Editar**, donde los clics seleccionan y la paleta, las teclas y
arrastra para cambiar la partitura; pulsa **E** de nuevo para volver a Leer. El cursor de reproducción nunca se mueve en Editar,
por lo que nunca estorba. En Leer, un intento de edición muestra «Pulsa E para editar la partitura» en la
barra inferior; al hacer clic en una herramienta que se arma (una marca, una alteración, una duración, un modo Mover o un modo de barra)
pasa a Editar y se arma allí.

### Seleccionar

- Haga clic en una nota o silencio para seleccionarlo. Un clic en una nota también suena.
- Arrastra un rectángulo sobre el pentagrama para seleccionar todo lo que toca.
- **Shift** o **Ctrl** y haga clic en agrega una nota a la selección o la elimina.
- **Ctrl+A** selecciona cada nota y silencio (*Editar ▸ Seleccionar todas las notas*).
- Haga clic en el pentagrama desnudo, sin ningún valor de nota elegido en la paleta, para anular la selección.

**Donde comienza la reproducción.** En **Leer**, mientras la música está detenida o en pausa, un clic en una nota o en el pentagrama mueve el cursor de reproducción allí y la reproducción comienza desde ahí. En **Editar** el cursor nunca se mueve: hace clic en seleccionar. El puntero muestra lo que hará un clic: una cruz donde escribe una nota, la flecha simple en cualquier otro lugar (sobre una nota que selecciona; en el pentagrama desnudo mueve el cursor de reproducción en Leer). El cursor de texto es para el texto que escribes, nunca para el pentagrama.

### Mover

- Mantén pulsada una nota y arrástrala hacia arriba o abajo. Sigue la posición del pentagrama; al soltar cambia la altura en el texto. Con varias notas seleccionadas, arrastra una de ellas para moverlas todas.
- **Arriba** y **Abajo** mueven la selección un paso. **Ctrl+Arriba** y **Ctrl+Abajo** lo mueven una octava.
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
- **Marcas**: todo lo escrito en las notas para ser tocadas y leídas: articulaciones, ornamentos, dinámica, signos, expresión, tempo, repeticiones y pedales.
- **Partitura**: configuración de la pieza: clave, armadura, compás, líneas divisorias y títulos.
- **Instrumentos**: añade pentagramas de instrumentos, comprueba registros, extrae partes y transpone.
- **Ver**: zoom, cómo se muestra la partitura, las páginas y el texto.

Nuevo, Abrir, Guardar, Deshacer y Rehacer se encuentran justo después de las pestañas, e Importar, Grabar y Exportar en el extremo derecho, en cada pestaña.

### Anotaciones

En la pestaña **Escribir**, elige **A mano alzada** en **Anotaciones** y arrastra para dibujar,
o elige **Bloque de texto** y haz clic para introducir varias líneas. Los bloques de texto se
ajustan al borde derecho de la página. **Bloque LaTeX** acepta un fragmento de texto LaTeX,
incluidas fórmulas como `$x^2$`; para crear o editar uno es necesario tener `pdflatex` instalado
localmente. Euterpes usa el programa LaTeX indicado en Opciones (General ▸ LaTeX), o si no `pdflatex` o `xelatex` si están instalados; sin ninguno, Euterpes en Windows ofrece descargar uno pequeño (Tectonic), solo si aceptas, que la primera vez trae de internet los paquetes TeX que necesita el bloque. Selecciona **Mover anot.** para arrastrar una marca, haz doble clic en un bloque de
texto o LaTeX para editarlo, o selecciónalo y pulsa Delete para eliminarlo. Haz clic con el botón
derecho o pulsa Escape para desactivar la herramienta.

Elige **A mano alzada** para activar en **Escribir ▸ Anotaciones** los controles de color,
anchura (en espacios de pentagrama) y opacidad del lápiz. La anchura predeterminada es 0,2;
las flechas cambian la anchura en 0,1 y la opacidad en un 10 %. Cada trazo conserva sus propios
ajustes, también en las exportaciones renderizadas.

**Texto sobre la nota** y **Emoji sobre la nota**, en el mismo grupo, añaden marcas sobre una
nota, en vez de colocar bloques de anotación libremente en la página.

En Android, usa **Escribir ▸ Anotaciones** para dibujar o colocar un bloque de texto. Elige
**Mover anotaciones** para seleccionar y arrastrar una marca; usa los controles de edición y
eliminación para la marca seleccionada. El cuadro **Lápiz** establece el color, la anchura y la
opacidad. Los bloques LaTeX existentes se muestran y exportan, pero solo se pueden crear y
editar en el escritorio.

Las anotaciones se guardan por separado junto a la partitura como
`<score filename>.annotations.json`; mantén ambos archivos juntos. No son
texto LilyPond ni participan en el Deshacer del texto de la partitura. Consulta las
[exportaciones](import-export.md#exportar) para saber qué formatos las incluyen.

Haz clic en un símbolo para activarlo y pulsa una nota o arrastra el símbolo hasta ella. Aplicar de nuevo la misma marca, palabra, emoji o letra de ensayo la elimina. Una alteración cambia la nota del acorde en la que haces clic. **Letra** y **Acorde** funcionan igual: pulsa el botón, después una nota, y escribe. Puedes soltar una clave, armadura o indicación de compás en cualquier punto del compás.

| Grupo | Símbolos |
|---|---|
| Valores de nota | redonda, blanca, negra, corchea, semicorchea y fusa (teclas 1 a 6) |
| Puntillos y ligaduras | puntillo (.), ligadura con la siguiente nota |
| Silencios | un silencio de la misma duración (Delete); silencios de redonda, blanca, negra, corchea, semicorchea y fusa, que convierten la selección en el valor elegido |
| Alteraciones | sostenido (+), bemol (-), becuadro (=), doble sostenido y doble bemol; se imprime en todo caso (!), o entre paréntesis como cortesía (?). Un becuadro en una nota sin alteración imprime un recordatorio. |
| Articulaciones | staccato, staccatissimo, acento, tenuto, marcato, portato; fermata, corta y larga |
| Adornos | trino, mordente, mordente con apoyo, grupeto, arpegio y cesura. La reproducción interpreta las notas de los ornamentos. Un grupeto escrito con alteraciones se dibuja con ellas. |
| Línea de trino | **tr~** toma una primera nota y una última (pulsa primero la primera y luego la última): *tr* sobre la primera y una línea ondulada hasta la última. |
| Cuerdas y vientos | arco abajo, arco arriba, armónico, pizzicato Bartók, sordina, abierto y respiración |
| Octava | 8va y 8vb: pulsa la primera nota y luego la última. Las notas suenan igual y se imprimen una octava desplazadas; repite la acción para retirar el signo. |
| Dinámica | ppp a fff, sfz y fp; crescendo y decrescendo, como horquillas o como *cresc.* y *dim.* con una línea discontinua. La reproducción los sigue. Con varias notas seleccionadas, una horquilla va desde la primera hasta la última. Para *p* < *f*: seleccione las notas, elija crescendo, luego haga clic en la primera nota y elija *p*, y en la última y elija *f*. |
| Expresión | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, en cursiva en la nota seleccionada; *T* en Signos escribe cualquier otra palabra; su cuadro, al igual que el cuadro Títulos, tiene un botón **☺** que abre una cuadrícula de símbolos y emoji (signos musicales, flechas, matemáticas y griego, letras acentuadas, emoji) para hacer clic en el texto |
| Tempo | una marca en la nota seleccionada: palabra (Allegro, Andante… o una propia), pulsos por minuto o ambas, por ejemplo `\tempo "Allegro" 4 = 132`; al elegir una palabra se ofrece su velocidad habitual. También *rit.*, *acel.* y *a tempo*, en cursiva. |
| Repeticiones | repetir los compases seleccionados; repetir con dos finales (el último compás seleccionado es el primer final y el siguiente, el segundo); segno, coda, *D.C. al Fine*, *D.S. al Coda* y *Fine* en la nota seleccionada |
| Pedales | presione el pedal de sostenido (*Ped.*), levántelo (✱), cámbielo (levante y presione nuevamente) en la nota seleccionada; lo mismo otra vez se lo quita. Las notas suenan hasta que se levanta el pedal y el pedal de un piano sostiene ambas manos. El pedal **sostenuto** (*Sost. Ped.*, y su elevación) retiene sólo las notas que ya suenan cuando baja. **Una corda** y **tre corde** ponga y levante el pedal suave: las notas que se tocan debajo suenan más silenciosas. Cada pedal está separado: al configurar uno se abandonan los demás. La herramienta de línea de pedal dibuja el pedal como una línea desde la primera nota que pulses hasta la última. |
| Trémolo de dos notas | **a~b** toma dos notas de igual duración que se suceden (pulsa la primera y luego la segunda) y las escribe como un trémolo entre ellas, `\repeat tremolo`; las mismas dos notas otra vez lo eliminan. Se dibuja como una sola indicación y suena como las dos notas por turno. |
| Segunda voz | **2nd** convierte el compás de la nota que pulsas en dos voces: el compás queda como estaba y una segunda voz, con plicas hacia abajo, contiene un silencio; pulsa este silencio para escribir notas en ella. |
| Tresillos y notas de adorno | **Tresillo** divide una nota en un tresillo de la misma duración. Las dos herramientas de notas de adorno escriben una un semitono por encima de la nota. |
| Digitación | números del 0 al 5 encima de una nota, configurados desde el grupo Digitación de la pestaña Marcas en la nota en la que se hizo clic; intercambiado a través de MusicXML |
| Glisando | una línea de una nota a la siguiente, interpretada deslizando entre los semitonos intermedios; se añade desde la pestaña Marcas |
| Trémolo | trazos sobre la plica, interpretados repitiendo la nota; desde la pestaña Marcas puede ser de corchea, semicorchea o fusa. Un trémolo entre dos notas es el trémolo de dos notas anterior. |
| Cesura y respiración | la cesura se dibuja sobre la línea superior y se oye como un pulso de silencio; la respiración produce una breve pausa antes de la siguiente nota. Ambas están en la pestaña Marcas. |
| Líneas divisorias | doble barra y barra final, escritas al final del compás de la nota pulsada |
| Claves | sol, tenor, fa y do (alto) |
| Compases | 2/4, 3/4, 4/4, 6/8 |

Al elegir un valor de nota, las notas seleccionadas cambian a ese valor y **las notas nuevas obtienen ese valor**.

### Escribe nuevas notas

- Con un valor de nota elegido, haga clic en un lugar vacío del pentagrama: una nota se escribe allí, en un silencio o después de la última nota.
- Presione **A** a **G** para agregar esa nota después de la selección, en el valor elegido.
- Suelta un valor de nota de la paleta al pentagrama para escribir uno donde lo sueltas.

### Editar varias notas

Seleccione, entonces:

| A | Hacer |
|---|---|
| Copiar, cortar, pegar | **Ctrl+C**, **Ctrl+X**, **Ctrl+V**. Las notas se pegan después de la nota que ha seleccionado. |
| Duplicar | **Ctrl+D** pega una copia justo después de la selección. |
| Eliminar | **Delete** o **Backspace** convierte las notas en silencios. |
| Transponer | *Editar ▸ Transponer…* (**Ctrl+Shift+T**), por un intervalo, hacia arriba o hacia abajo, o *A una tecla*, para las notas seleccionadas o la partitura completa. |
| Títulos | *Partitura ▸ Títulos*, o doble clic en el encabezado de la página: dedicatoria, título, subtítulo, compositor y número de catálogo (*Op.*, *BWV*), escritos en `\header`. Puede aparecer una imagen sobre el compositor. Un Deshacer revierte el cambio. |

Cada uno es un paso para Deshacer y ninguna nota fuera de la selección cambia.

Todos estos también están en el menú *Editar*.

## Barras enteras

Arma una herramienta **Compás** (*Escribir ▸ Compases*): **Todos los pentagramas** o **Este pentagrama** para mover la música de un pentagrama solo. Aparece un **⊕** encima de cada línea de compás (sobre cada pentagrama con *Este pentagrama*): haz clic en él para escribir un compás vacío allí. **Arrastra** una barra sobre otra para moverla a ese lugar. Haga clic en una barra para elegirla; **Shift** y al hacer clic en otra barra se eligen todas las barras intermedias, y al arrastrar una de ellas se mueven todas. Luego use *Acciones de barra* debajo de las dos herramientas, o las teclas:

| A | Hacer |
|---|---|
| Inserte una barra vacía antes | **Insertar** |
| Añadir un compás vacío al final | *Acciones de compás ▸ Añadir un compás vacío al final* |
| Duplicarlo | **Ctrl+D** |
| Eliminarlo | **Delete** |
| Vaciarlo dejando silencios | *Acciones de compás ▸ Vaciar: silencios* |
| Muévelo antes o después | **Alt+Izquierda**, **Alt+Derecha** |

En un pentagrama, insertar, duplicar o eliminar un compás desplaza la música posterior de ese pentagrama, y los silencios completan el final de cualquier pentagrama que quede corto. Los signos escritos entre compases, como un cambio de clave o una repetición, permanecen en su sitio. Cada operación puede deshacerse.

Se verifica cada cambio: a menos que cada compás de cada pentagrama contenga exactamente sus notas, no se cambia nada y la barra inferior lo dice. Esto sucede con algunas músicas escritas de maneras inusuales, como voces que atraviesan líneas de compás o `\parallelMusic`, y cuando un movimiento colocaría un compás en uno de otra longitud. Cambie dichas barras en el texto.

## Claves, metros y claves

Arrastre una clave o un compás desde la paleta a una nota para colocar `\clef` o `\time` antes. Para obtener una nueva clave, elija una en el grupo **Clave** de la pestaña Partitura y haga clic en una nota (siete claves comunes, u *Otra clave…* para las treinta); está escrito como `\key d \major` al comienzo de esa barra. Se aplica un cambio de clave o de tiempo a cada pentagrama de la partitura, y el pentagrama de un instrumento transpositor obtiene la clave que lee (el concierto en re mayor es mi mayor para un clarinete en si bemol); una clave cambia sólo su propio pentagrama. Agregue pentagramas completos de instrumentos con **Agregar instrumento** de la pestaña Instrumentos ([Composición](composition.md)).

## Jugando mientras escribes

Juega (**Ctrl+Espacio**) en cualquier momento. Los pentagramas sin ninguna nota en una línea se dejan fuera de esa línea, como pregunta el preludio de Rachmaninoff, y los clics aún encuentran el pentagrama correcto.

Las líneas de la partitura se espacian según lo que se dibuja: si las notas, marcas o
palabras de un pentagrama tocan las del pentagrama inferior, la línea se vuelve a dibujar
con espacio entre ellos. El nombre de un instrumento aparece a la izquierda de cada
línea, sin invadir las llaves; un nombre de varias palabras pasa a dos líneas cuando así
su columna es más estrecha. Una palabra que cruzaría una ligadura de expresión se aparta
de ella, y una indicación de octava sobre varias voces de un pentagrama se dibuja una
sola vez.

## Las páginas de la partitura

La partitura puede mostrar una página cada vez (**Ver ▸ Mostrar una página a la vez**, Ctrl+Shift+P), cambiar de página con **Ctrl+Izquierda** y **Ctrl+Derecha**, o seguir el cursor en una línea musical. Una página representa una hoja real: *Opciones ▸ General* permite elegir A3, A4, A5, Carta, Legal, Tabloide o un tamaño personalizado en milímetros, vertical u horizontal. Las páginas se dividen en líneas divisorias, por lo que una línea de música nunca se corta. El valor inicial es A4 con márgenes de 2 cm; *Ajustar a la ventana* adapta el tamaño a la ventana.

La página de la pantalla es una vista previa de la impresión: *Exportar como PDF* coloca sus páginas en el mismo papel, en el mismo tamaño que las imprimiría una impresora.

## Grabado con calidad de impresión

El pentagrama que editas es el grabado rápido del propio Euterpes. Si está instalado [LilyPond](https://lilypond.org/), *Exportar* también ofrece PDF, PNG y SVG grabados por LilyPond y una vista previa de impresión. LilyPond se encuentra en los lugares habituales; si no, diga dónde está en Opciones. Cuando LilyPond no puede grabar una partitura, una ventana muestra lo que dice, con un botón **Ir a línea**. Consulte [Grabado LilyPond](lilypond.md).

## Seguridad

Los archivos LilyPond pueden contener programas (Esquema). El propio lector de Euterpes no los ejecuta, pero LilyPond sí lo hace cuando graba. No grabes una partitura de alguien en quien no confías a menos que la hayas leído.
