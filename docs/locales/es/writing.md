# Escribir música

Una partitura en Euterpes es un archivo de texto LilyPond `.ly`. Lo escribes de dos maneras, una al lado de la otra en la página **Escribir**: en el texto y en el pentagrama. Ambos cambian el mismo texto, para que puedas cambiar cuando quieras.

![La página de escritura](../website/assets/screenshots/write-light.png)

## El texto es la verdad.

Euterpes nunca guarda una copia separada de la partitura que escribe en el archivo. Cuando haces clic o arrastras el pentagrama, el programa realiza un pequeño cambio en el texto y lo aplica, como si lo hubieras escrito. Todo lo demás en el archivo permanece exactamente como lo escribiste: comentarios, espacios, comandos que Euterpes no conoce.

Esto también significa que **Ctrl+Z** deshace una edición de pentagrama como cualquier escritura, un paso para cada acción. Las flechas **Deshacer** y **Rehacer** se encuentran justo después de las pestañas de la cinta, al lado de Nuevo, Abrir y Guardar, por lo que están allí sea cual sea la pestaña abierta; están atenuados y no hay nada que deshacer o rehacer.

## Escribiendo en el texto

Escriba LilyPond. Una puntuación mínima:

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

Deja de escribir por un momento y el personal te sigue. La barra inferior reproduce la música que ves.

**Problemas.** Lo que Euterpes no puede leer está subrayado en el texto. Coloque el mouse sobre el subrayado para leer por qué. Un cartel en la barra inferior cuenta los problemas; haz clic en él para ir al siguiente. Un problema no impide que el resto de la partitura se muestre y se reproduzca. Las cosas que el lector guarda pero no dibuja no son problemas. [Texto de partitura](score-text.md) enumera lo que se entiende.

**Texto y pentagrama juntos.** Haga clic en una nota del pentagrama y se seleccionará su texto. Mueva el cursor de texto y su nota se resalta.

**Ocultar el texto.** El botón a la izquierda de la barra de herramientas, **Ctrl+T**, o la cinta en el divisor desliza el texto hacia la izquierda y hacia atrás, en el ancho que lo dejaste. *Ver ▸ Mostrar el texto* hace lo mismo. El tamaño del texto se establece en Opciones.

## Escribiendo en el personal

### Leer y editar

Una pieza se abre en **Leer**: nada de lo que hagas en el pentagrama la cambia: ni un clic, ni un arrastre, ni un
clave. Un clic en una nota se mueve donde comienza la reproducción, para que puedas escuchar desde allí. Presione **E** o el
botón de lápiz al lado de Deshacer para cambiar a **Editar**, donde los clics seleccionan y la paleta, las teclas y
Arrastra cambiar la puntuación y **E** nuevamente para volver a Leer. El cursor de reproducción nunca se mueve en Editar,
por lo que nunca estorba. En Leer un cambio que intentas dice "Presiona E para cambiar la puntuación" en el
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

- Pulsa sobre una nota y arrástrala hacia arriba o hacia abajo. Avanza junto al bastón; soltar cambia el tono del texto. Con varias notas seleccionadas, presiona sobre una de ellas para moverlas todas.
- **Arriba** y **Abajo** mueven la selección un paso. **Ctrl+Arriba** y **Ctrl+Abajo** lo mueven una octava.
- Arrastra una nota **de lado** a otro tiempo de su voz: toma el lugar de la nota o silencio de la misma duración allí, y su antiguo lugar se convierte en un silencio, por lo que el compás aún suma. One Undo lo recupera. Un arrastre debe ser mayormente transversal, más que el ancho de una nota; un arrastre que sube o baja cambia el tono.

### La paleta

La paleta se encuentra encima del pentagrama, en las pestañas de la cinta:

- **Escribir**: el modo del mouse (Escribir o Seleccionar), valores de notas, silencios, alteraciones, el portapapeles y palabras (letras).
- **Marcas**: todo lo escrito en las notas para ser tocadas y leídas: articulaciones, ornamentos, dinámica, signos, expresión, tempo, repeticiones y pedales.
- **Partitura**: cómo está configurada la pieza: clave, clave, tiempo, compases y títulos.
- **Instrumentos**: agregue el pentagrama de un instrumento, verifique rangos, extraiga una parte y transponga.
- **Ver**: zoom, cómo se muestra la partitura, las páginas y el texto.

Nuevo, Abrir, Guardar, Deshacer y Rehacer se encuentran justo después de las pestañas, e Importar, Grabar y Exportar en el extremo derecho, en cada pestaña.

Haga clic en un símbolo para armarlo, luego haga clic en las notas en las que continúa o arrástrelo a una nota. La misma marca, palabra, emoji o letra de ensayo por segunda vez se lo quita. Una alteración cambia la nota de un acorde en el que haces clic. **Letra** y **Acorde** funcionan de la misma manera: haz clic en el botón, luego en una nota y escribe. Se puede dejar caer una clave, clave o metro en cualquier lugar de un compás.

| Grupo | Símbolos |
|---|---|
| Valores de nota | entero, mitad, cuarto, octavo, decimosexto, trigésimo segundo (teclas 1 a 6) |
| Puntos y lazos | punto (.), vincular a la siguiente nota |
| Descansos | un resto de la misma longitud (Delete); descansos enteros, medios, cuartos, octavos, decimosextos y treinta segundos, que convierten la selección en un silencio de ese valor |
| Accidentes | sostenido (+), bemol (-), natural (=), doble sostenido, doble bemol; el accidental impreso de todos modos (!), o entre paréntesis como cortesía (?). Natural en una nota que no tiene ninguno imprime un recordatorio de natural. |
| Articulaciones | staccato, staccatissimo, acento, tenuto, marcato, portato; fermata, corta y larga |
| Adornos | trino, mordiente, prall trino, giro, arpegio. La reproducción reproduce sus notas. |
| Cuerdas y vientos | arco abajo, arco arriba, armónico, chasquido pizzicato, detenido, abierto |
| Octava | 8va y 8vb: haga clic en la primera nota y luego en la última. Las notas suenan como antes y se imprimen a una octava de distancia; Lo mismo otra vez sobre las mismas notas quita la firma. |
| Dinámica | ppp a fff, sfz y fp; crescendo y decrescendo, como horquillas o como *cresc.* y *dim.* con una línea discontinua. La reproducción los sigue. Con varias notas seleccionadas, una horquilla va desde la primera hasta la última. Para *p* < *f*: seleccione las notas, elija crescendo, luego haga clic en la primera nota y elija *p*, y en la última y elija *f*. |
| Expresión | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, en cursiva en la nota seleccionada; *T* en Signos escribe cualquier otra palabra; su cuadro, al igual que el cuadro Títulos, tiene un botón **☺** que abre una cuadrícula de símbolos y emoji (signos musicales, flechas, matemáticas y griego, letras acentuadas, emoji) para hacer clic en el texto |
| Tiempo | una marca de tempo en la nota seleccionada: una palabra (Allegro, Andante… o la tuya propia), entrepiernas de un minuto, o ambas, escritas `\tempo "Allegro" 4 = 132`; elegir una palabra ofrece su velocidad habitual. *rit.*, *acel.* y *a tempo* en cursiva. |
| Se repite | repetir los compases seleccionados; repetir con dos finales (el último compás seleccionado es el primer final, el compás después de la selección el segundo); signo; coda; *CORRIENTE CONTINUA. al bien*, *D.S. al Coda* y *Fine* en la nota seleccionada |
| Pedales | presione el pedal de sostenido (*Ped.*), levántelo (✱), cámbielo (levante y presione nuevamente) en la nota seleccionada; lo mismo otra vez se lo quita. Las notas suenan hasta que se levanta el pedal y el pedal de un piano sostiene ambas manos. El pedal **sostenuto** (*Sost. Ped.*, y su elevación) retiene sólo las notas que ya suenan cuando baja. **Una corda** y **tre corde** ponga y levante el pedal suave: las notas que se tocan debajo suenan más silenciosas. Cada pedal está separado: al configurar uno se abandonan los demás. |
| Trillizos y notas de gracia | **Triplete** divide una nota en un triplete de la misma duración. Las dos herramientas de notas de adorno escriben una antes de una nota, un paso por encima de ella. |
| Digitación | números del 0 al 5 encima de una nota, configurados desde el grupo Digitación de la pestaña Marcas en la nota en la que se hizo clic; intercambiado a través de MusicXML |
| Glisando | una línea de una nota a la siguiente, tocada como un deslizamiento a través de los semitonos intermedios; establecer desde la pestaña Marcas |
| Trémolo | trazos a lo largo de la plica, ejecutados mientras se repetía la nota; establezca desde la pestaña Marcas en octavos, dieciseisavos o treinta segundos. Todavía se muestra escrito un trémolo entre dos notas. |
| Cesura y respiración | se dibuja una cesura a lo largo de la línea superior y se escucha como un latido de silencio; Se escucha una marca de aliento como un breve levantamiento antes de la siguiente nota. Ambos están en la pestaña Marcas. |
| Líneas de compás | líneas de compás doble y final, escritas en el end del compás de la nota en la que se hizo clic |
| Claves | agudos, tenor, bajo, alto |
| Metros | 2/4, 3/4, 4/4, 6/8 |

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
| Delete | **Delete** o **Backspace** convierte las notas en silencios. |
| Transponer | *Editar ▸ Transponer…* (**Ctrl+Shift+T**), por un intervalo, hacia arriba o hacia abajo, o *A una tecla*, para las notas seleccionadas o la partitura completa. |
| Títulos | *Partitura ▸ Títulos*, o haga doble clic en los títulos en el encabezado de la página: la dedicatoria, título, subtítulo, compositor y número de catálogo (*Op.*, *BWV*), escritos en la `\header`. Queda una imagen sobre el nombre del compositor. One Undo devuelve el cambio. |

Cada uno es un paso para Deshacer y ninguna nota fuera de la selección cambia.

Todos estos también están en el menú *Editar*.

## Barras enteras

Arma una herramienta **Compás** (*Escribir ▸ Compases*): **Todos los pentagramas** o **Este pentagrama** para mover la música de un pentagrama solo. Aparece un **⊕** encima de cada línea de compás (sobre cada pentagrama con *Este pentagrama*): haz clic en él para escribir un compás vacío allí. **Arrastra** una barra sobre otra para moverla a ese lugar. Haga clic en una barra para elegirla; **Shift** y al hacer clic en otra barra se eligen todas las barras intermedias, y al arrastrar una de ellas se mueven todas. Luego use *Acciones de barra* debajo de las dos herramientas, o las teclas:

| A | Hacer |
|---|---|
| Inserte una barra vacía antes | **Insertar** |
| Agregue una barra vacía en end | *Acciones de barra ▸ Agregar una barra vacía en el end* |
| Duplicarlo | **Ctrl+D** |
| Delete eso | **Delete** |
| Vaciarlo dejando restos | *Acciones de barra ▸ Vaciarla: descansa* |
| Muévelo antes o después | **Alt+Izquierda**, **Alt+Derecha** |

En un pentagrama, una barra insertada, duplicada o eliminada mueve la música posterior de ese pentagrama, y ​​los silencios llenan el end de cualquier pentagrama que se quede corto. Los signos escritos entre compases, como un cambio de clave o un signo de repetición, permanecen donde están cuando se mueven los compases. Cada uno es un Deshacer.

Se verifica cada cambio: a menos que cada compás de cada pentagrama contenga exactamente sus notas, no se cambia nada y la barra inferior lo dice. Esto sucede con algunas músicas escritas de maneras inusuales, como voces que atraviesan líneas de compás o `\parallelMusic`, y cuando un movimiento colocaría un compás en uno de otra longitud. Cambie dichas barras en el texto.

## Claves, metros y claves

Arrastre una clave o un compás desde la paleta a una nota para colocar `\clef` o `\time` antes. Para obtener una nueva clave, elija una en el grupo **Clave** de la pestaña Partitura y haga clic en una nota (siete claves comunes, u *Otra clave…* para las treinta); está escrito como `\key d \major` al comienzo de esa barra. Se aplica un cambio de clave o de tiempo a cada pentagrama de la partitura, y el pentagrama de un instrumento transpositor obtiene la clave que lee (el concierto en re mayor es mi mayor para un clarinete en si bemol); una clave cambia sólo su propio pentagrama. Agregue pentagramas completos de instrumentos con **Agregar instrumento** de la pestaña Instrumentos ([Composición](composition.md)).

## Jugando mientras escribes

Juega (**Ctrl+Espacio**) en cualquier momento. Los pentagramas sin ninguna nota en una línea se dejan fuera de esa línea, como pregunta el preludio de Rachmaninoff, y los clics aún encuentran el pentagrama correcto.

## Las páginas de la partitura

La partición puede mostrar una página a la vez (**Ver ▸ Mostrar una página a la vez**, Ctrl+Shift+P), pasar páginas con **Ctrl+Izquierda** y **Ctrl+Derecha** al lado de las flechas de página encima de la partitura, o seguir el cursor a lo largo de una línea de música. Una página es una hoja de papel: Opciones ▸ General elige su papel (A3, A4, A5, Carta, Legal o Tabloide, una hoja medida usted mismo en milímetros, colocada en posición vertical o de lado) y las páginas se dividen en las líneas de compás, por lo que una línea de música nunca se corta en dos. El papel es A4 con márgenes de 2 cm hasta que elijas otro; *Ajustar a la ventana* da a las páginas el tamaño de la ventana.

La página de la pantalla es una vista previa de la impresión: *Exportar como PDF* coloca sus páginas en el mismo papel, en el mismo tamaño que las imprimiría una impresora.

## Grabado con calidad de impresión

El pentagrama que editas es el grabado rápido del propio Euterpes. Si está instalado [LilyPond](https://lilypond.org/), *Exportar* también ofrece PDF, PNG y SVG grabados por LilyPond y una vista previa de impresión. LilyPond se encuentra en los lugares habituales; si no, diga dónde está en Opciones. Cuando LilyPond no puede grabar una partitura, una ventana muestra lo que dice, con un botón **Ir a línea**. Consulte [Grabado LilyPond](lilypond.md).

## Seguridad

Los archivos LilyPond pueden contener programas (Esquema). El propio lector de Euterpes no los ejecuta, pero LilyPond sí lo hace cuando graba. No grabes una partitura de alguien en quien no confías a menos que la hayas leído.
