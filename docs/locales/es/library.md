# La biblioteca

La biblioteca es una carpeta donde Euterpes guarda sus piezas juntas, de la misma manera que Calibre guarda los libros.

![La página de la biblioteca](../../../website/assets/screenshots/library-light.png)

## Elige dónde vive

El instalador de Windows pregunta en su página *Biblioteca*; la ubicación sugerida es *Documentos\Euterpes\Library*, o la carpeta que usaste anteriormente. Puedes elegir cualquier carpeta. Reinstalar conserva la ubicación sin añadir nada. Con el ZIP portátil y en Linux, donde no hay instalador, Euterpes pregunta la primera vez **¿Dónde debe estar la biblioteca?** Puedes cambiarla después con **Cambiar ubicación de la biblioteca…** en la página Biblioteca; **Elegir una biblioteca…** aparece cuando aún no existe ninguna.

Una biblioteca nueva está llena de diez piezas para probar, ordenadas en carpetas por época y luego por autor (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *El epitafio de Seikilos*, bajo *Antigüedad* (la partitura con la que abre Euterpes, con su dibujo de Seikilos)
- Bach, *Polonesa en fa mayor*
- Petzold, *Minueto en sol* (sus primeros ocho compases: la partitura con la que solía abrir Euterpes)
- Mozart, *Menueto KV 2*
- Beethoven, *Sonata para piano núm. 1, I. Allegro*
- Chopin, *Nocturno op. 9 núm. 2*
- Debussy, *Claro de luna*
- Rachmaninov, *Preludio op. 3 núm. 2*
- Beethoven, *Sinfonía núm. 5, I. Allegro con brio*, y *Concierto para piano núm. 3,
  I. Allegro con brio*: primeros movimientos completos, partituras íntegras de doce y
  diecisiete pentagramas, con instrumentos transpositores y un sonido para cada uno, para
  probar la disposición y la reproducción de una orquesta. Están compuestos a partir de
  las fuentes LilyPond del Mutopia Project, que Euterpes abre tal como están escritas.

Una biblioteca creada por una versión anterior recibe, una sola vez, las piezas que
incluyen las versiones más nuevas; una pieza que elimines no se vuelve a añadir.

La preparación de la biblioteca y el renderizado de audio se realizan en segundo plano, y la página muestra su progreso.

## Navegar y abrir

Abre **Biblioteca** (**Ctrl+5**). **Buscar**, sobre el árbol, conserva las piezas en cuyo título, compositor, número de catálogo, año, carácter, fuente o carpeta aparecen todas las palabras que escribes; no distingue mayúsculas ni acentos. El árbol refleja exactamente las carpetas de la biblioteca: cada carpeta es una categoría y cada pieza, una hoja. Los nombres se guardan en kebab-case (`late-romantic`) y se muestran con espacios y mayúsculas (*Late Romantic*); cada pieza muestra su título. Al hacer clic, aparecen compositor, número de catálogo, año, carácter, fuente y licencia. Si la carpeta contiene un PDF, se muestran sus primeras doce páginas junto a los detalles.

## Organízalo

Haz clic derecho en el árbol para **Nueva categoría…**, **Cambiar nombre de categoría…** y **Eliminar categoría** (solo si está vacía). En una pieza, **Renombrar pieza…** cambia el título y, a la vez, el nombre de su carpeta y de los archivos correspondientes (`.ly`, `.pdf`, `.wav`, `.mid`); **Quitar pieza…** pide confirmación y mueve la carpeta a la papelera, desde donde puede restaurarse. **Mostrar en carpeta** abre una pieza o categoría en el explorador de archivos. Arrastra una pieza o categoría a otra categoría para moverla, o al espacio vacío para llevarla al nivel superior. Cada acción modifica también las carpetas del disco, de modo que la biblioteca y la página no divergen. También funciona al revés: crea, renombra, mueve o elimina carpetas en el explorador, o edita el `metadata.json` de una pieza; la página muestra el cambio poco después. Una biblioteca creada por una versión anterior, con las piezas directamente debajo de una época, se reorganiza por época y autor la próxima vez que se abra; las piezas colocadas en otro sitio permanecen allí.

**Abrir para practicar** abre la pieza en la página Escribir como una partitura **nueva y sin guardar**. Un doble clic en el árbol hace lo mismo. La biblioteca no cambia por lo que hagas con la copia. Guarda para conservar tus ediciones (**Ctrl+S**).

## Agrega una pieza

Presione **Agregar una pieza…** en la página Biblioteca, o **Ctrl+Shift+I** (*Archivo ▸ Agregar a la biblioteca…*), y elija un archivo para traer: un archivo LilyPond, MusicXML, MIDI, un archivo LaTeX, un escaneo o una grabación (consulte [Importar y exportar](import-export.md)). Llega un archivo LilyPond tal como está escrito, con las imágenes al lado que nombra. La partitura que tienes abierta nunca se toca. Euterpes lee el archivo y adivina el título y el compositor. Compruébelos, complete *Número de catálogo*, *Año*, *Carácter*, *Fuente*, *Licencia* y *Carpeta* (por ejemplo `romantic/chopin`), y confirme. Luego, Euterpes crea el PDF, MIDI y el audio de la pieza.

## ¿Qué hay en el disco?

Cada pieza tiene una carpeta, con el nombre de la pieza, que contiene:

- la fuente LilyPond (`.ly`),
- su archivo MIDI,
- su PDF grabado,
- su audio (WAV, renderizado por el sintetizador incorporado),
- `metadata.json`.

Las carpetas encima de la propia pieza son tuyas para organizarlas por compositor, época o cualquier otra cosa, con la profundidad que desees, desde la página o en tu administrador de archivos. Una carpeta con una `metadata.json` es una pieza. Puede copiar, hacer una copia de seguridad o sincronizar la carpeta de la biblioteca como cualquier otra.

Una biblioteca cuyo audio se creó con una versión anterior se renderiza nuevamente una vez, en segundo plano.

Las piezas que se envían con Euterpes son de dominio público o bajo licencias Creative Commons Attribution-ShareAlike; cada uno muestra su fuente y licencia en sus detalles.
