# La biblioteca

La biblioteca es una carpeta donde Euterpes guarda sus piezas juntas, de la misma manera que Calibre guarda los libros.

![La página de la biblioteca](../website/assets/screenshots/library-light.png)

## Elige dónde vive

El instalador de Windows pregunta en su página *Biblioteca*; la sugerencia es *Documentos\Euterpes\Library*, o la carpeta que usaste antes. Elija cualquier carpeta. La instalación nuevamente mantiene la biblioteca donde está y no le agrega nada. Con el zip portátil y en Linux, donde ningún instalador pregunta, Euterpes pregunta **¿Dónde debería vivir?** la primera vez. Puedes cambiarlo más tarde con **Cambiar ubicación de la biblioteca...** en la página Biblioteca; **Elija una biblioteca...** aparece cuando todavía no hay ninguna.

Una biblioteca nueva está llena de ocho piezas para probar, ordenadas en carpetas por época y luego por autor (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *El epitafio de Seikilos*, bajo *Antigüedad* (la partitura con la que abre Euterpes, con su dibujo de Seikilos)
- Bach, *Polonesa en fa mayor*
- Petzold, *Minueto en sol* (sus primeros ocho compases: la partitura con la que solía abrir Euterpes)
- Mozart, *Menueto KV 2*
- Beethoven, *Sonata para piano núm. 1, I. Allegro*
- Chopin, *Nocturno op. 9 núm. 2*
- Debussy, *Claro de luna*
- Rachmaninov, *Preludio op. 3 núm. 2*

La configuración y la reproducción del audio se realizan en segundo plano, y la página lo dice mientras lo hacen.

## Navegar y abrir

Abra **Biblioteca** (**Ctrl+5**). **Buscar** encima del árbol mantiene las piezas cuyo título, compositor, número de catálogo, año, carácter, fuente o carpeta contiene cada palabra que escribe; Las mayúsculas y los acentos no cuentan. El árbol es exactamente el árbol de carpetas de la biblioteca: cada carpeta es una categoría, cada pieza una hoja. Los nombres de las carpetas están en formato kebab en el disco y se muestran en mayúsculas y minúsculas (`late-romantic` se muestra como *Late Romantic*); una pieza muestra su título. Haga clic en uno para ver su compositor, número de catálogo, año, carácter, fuente y licencia. Cuando la carpeta de la pieza contiene un PDF, sus páginas muestran junto a los detalles, las primeras doce, para desplazarse.

## Organízalo

Haga clic derecho en el árbol para **Nueva categoría…**, **Cambiar nombre de categoría…** y **Eliminar categoría** (solo una vacía). En una pieza, **Renombrar pieza…** le da un nuevo título, y su carpeta y los archivos que llevan su nombre (`.ly`, `.pdf`, `.wav`, `.mid`) el nombre que va con el título; **Quitar pieza…** pregunta primero, luego mueve su carpeta a la papelera, donde se puede restaurar. **Mostrar en carpeta** abre la carpeta de una pieza o categoría en el administrador de archivos. Arrastre una pieza o una categoría a otra categoría para moverla allí, o al espacio vacío para moverla a la parte superior. Cada uno de ellos hace lo mismo con las carpetas del disco a la vez, por lo que la carpeta de la biblioteca y la página nunca difieren. También funciona al revés: crea, renombra, mueve carpetas delete en el administrador de archivos, o edita el `metadata.json` de una pieza, y la página muestra el cambio un momento después. Una biblioteca creada con una versión anterior, con las piezas justo debajo de la carpeta de una época, se reorganiza por época y autor la próxima vez que se abre; Las piezas que colocaste en otro lugar permanecen donde están.

**Abierto para practicar** abre la pieza en la página Escribir como una partitura **nueva y no guardada**. Al hacer doble clic en una pieza del árbol, se abre de inmediato, sin pasar por el botón. La biblioteca en sí nunca cambia por lo que usted hace con la copia. Guárdelo para conservar sus ediciones (**Ctrl+S**).

## Agrega una pieza

Presione **Agregar una pieza…** en la página Biblioteca, o **Ctrl+Shift+I** (*Archivo ▸ Agregar a la biblioteca…*), y elija un archivo para traer: un archivo LilyPond, MusicXML, MIDI, un archivo LaTeX, un escaneo o una grabación (consulte [Importar y exportar](import-export.md)). Llega un archivo LilyPond tal como está escrito, con las imágenes al lado que nombra. La partitura que tienes abierta nunca se toca. Euterpes lee el archivo y adivina el título y el compositor. Compruébelos, complete *Número de catálogo*, *Año*, *Carácter*, *Fuente*, *Licencia* y *Carpeta* (por ejemplo `romantic/chopin`), y confirme. Luego, Euterpes crea el PDF, MIDI y el audio de la pieza.

## ¿Qué hay en el disco?

Cada pieza tiene una carpeta, con el nombre de la pieza, que contiene:

- la fuente LilyPond (`.ly`),
- su archivo MIDI,
- está grabado PDF,
- su audio (WAV, renderizado por el sintetizador incorporado),
-`metadata.json`.

Las carpetas encima de la propia pieza son tuyas para organizarlas por compositor, época o cualquier otra cosa, con la profundidad que desees, desde la página o en tu administrador de archivos. Una carpeta con una `metadata.json` es una pieza. Puede copiar, hacer una copia de seguridad o sincronizar la carpeta de la biblioteca como cualquier otra.

Una biblioteca cuyo audio se creó con una versión anterior se renderiza nuevamente una vez, en segundo plano.

Las piezas que se envían con Euterpes son de dominio público o bajo licencias Creative Commons Attribution-ShareAlike; cada uno muestra su fuente y licencia en sus detalles.
