# La biblioteca

La biblioteca es una carpeta donde Euterpes guarda tus piezas juntas, como Calibre guarda los libros.

![La página Biblioteca](../../../website/assets/screenshots/library-light.png)

## Elige dónde vive

El instalador de Windows pregunta en su página *Library*; la ubicación sugerida es *Documentos\Euterpes\Library*, o la carpeta que usaste anteriormente. Puedes elegir cualquier carpeta. Reinstalar conserva la ubicación sin añadir nada. Con el ZIP portátil y en Linux, donde no hay instalador, Euterpes pregunta en su lugar **¿Dónde debe guardarse?** la primera vez. Puedes cambiarla después con **Cambiar la ubicación de la biblioteca…** en la página Biblioteca; **Elegir una biblioteca…** aparece cuando aún no existe ninguna.

Una biblioteca nueva se llena con diez piezas para probar, ordenadas en carpetas por época y luego por autor (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *El epitafio de Seikilos*, bajo *Antigüedad* (la partitura con la que abre Euterpes, con su dibujo de Seikilos)
- Bach, *Polonesa en fa mayor*
- Petzold, *Minueto en sol* (sus primeros ocho compases: la partitura con la que solía abrir Euterpes)
- Mozart, *Menuet KV 2*
- Beethoven, *Sonata para piano n.º 1, I. Allegro*
- Chopin, *Nocturno op. 9 n.º 2*
- Debussy, *Clair de lune*
- Rachmaninov, *Preludio op. 3 n.º 2*
- Beethoven, *Sinfonía n.º 5, I. Allegro con brio*, y *Concierto para piano n.º 3,
  I. Allegro con brio*: primeros movimientos completos, partituras íntegras de doce y
  diecisiete pentagramas, con instrumentos transpositores y un sonido para cada uno, para
  probar la disposición y la reproducción de una orquesta. Están compuestos a partir de
  las fuentes LilyPond del Mutopia Project, que Euterpes abre tal como están escritas.

Una biblioteca creada por una versión anterior recibe, una sola vez, las piezas que
incluyen las versiones más nuevas; una pieza que elimines no se vuelve a añadir.

La preparación y la generación del audio se hacen en segundo plano, y la página lo indica mientras tanto.

## Navegar y abrir

Abre **Biblioteca** (**Ctrl+5**). **Buscar**, sobre el árbol, conserva las piezas en cuyo título, compositor, número de catálogo, año, carácter, fuente o carpeta aparecen todas las palabras que escribes; no distingue mayúsculas ni acentos. El árbol refleja exactamente las carpetas de la biblioteca: cada carpeta es una categoría y cada pieza, una hoja. Los nombres se guardan en kebab-case (`late-romantic`) y se muestran con espacios y mayúsculas (*Late Romantic*); cada pieza muestra su título. Al hacer clic, aparecen compositor, número de catálogo, año, carácter, fuente y licencia. Si la carpeta contiene un PDF, se muestran sus primeras doce páginas junto a los detalles.

## Organízalo

**Nueva categoría…**, junto a *Añadir una pieza…*, crea una categoría. Haz clic derecho en el árbol también para eso, y para **Renombrar categoría…** y **Eliminar categoría** (solo si está vacía). En una pieza, **Renombrar pieza…** cambia el título y, a la vez, el nombre de su carpeta y de los archivos correspondientes (`.ly`, `.pdf`, `.wav`, `.mid`); **Eliminar pieza…** pide confirmación y mueve la carpeta a la papelera, desde donde puede restaurarse. **Mostrar en la carpeta** abre una pieza o categoría en el explorador de archivos. Arrastra una pieza o categoría a otra categoría para moverla, o al espacio vacío para llevarla al nivel superior. Cada acción modifica también las carpetas del disco, de modo que la biblioteca y la página no divergen. También funciona al revés: crea, renombra, mueve o elimina carpetas en el explorador, o edita el `metadata.json` de una pieza; la página muestra el cambio poco después. Una biblioteca creada por una versión anterior, con las piezas directamente debajo de una época, se reorganiza por época y autor la próxima vez que se abra; las piezas colocadas en otro sitio permanecen allí.

**Abrir esta pieza** abre la pieza en la página Escribir como una partitura **nueva y sin guardar**. Un doble clic en el árbol hace lo mismo. La biblioteca no cambia por lo que hagas con la copia. Guarda para conservar tus ediciones (**Ctrl+S**).

## Añade una pieza

Pulsa **Añadir una pieza…** en la página Biblioteca, o **Ctrl+Mayús+I** (*Archivo ▸ Añadir a la biblioteca…*), y elige un archivo para traer: un archivo LilyPond, MusicXML, MEI, ABC, MIDI, un archivo LaTeX, un escaneo o una grabación (consulta [Importar y exportar](import-export.md)). Un archivo LilyPond entra tal como está escrito, con las imágenes que nombra y que están a su lado. La partitura que tienes abierta nunca se toca. Euterpes lee el archivo y deduce un título y un compositor. Compruébalos, rellena *Número de catálogo*, *Año*, *Carácter*, *Fuente*, *Licencia* y *Carpeta* (por ejemplo `romantic/chopin`), y confirma. Luego, Euterpes crea el PDF, el MIDI y el audio de la pieza.

## Qué hay en el disco

Cada pieza tiene una carpeta, con el nombre de la pieza, que contiene:

- la fuente LilyPond (`.ly`),
- su archivo MIDI,
- su PDF dibujado,
- su audio (WAV: una pieza que añades suena con el soundfont elegido en Opciones; las piezas que vienen con Euterpes, y el audio que se vuelve a generar, usan el sintetizador interno),
- `metadata.json`.

Las carpetas por encima de la de cada pieza son tuyas: organízalas por compositor, época o lo que quieras, con la profundidad que desees, desde la página o en tu explorador de archivos. Una carpeta con un `metadata.json` es una pieza. Puedes copiar, respaldar o sincronizar la carpeta de la biblioteca como cualquier otra.

Una biblioteca cuyo audio se creó con una versión anterior se vuelve a generar una vez, en segundo plano.

Las piezas que vienen con Euterpes son de dominio público o tienen licencias Creative Commons Atribución-CompartirIgual; cada una muestra su fuente y su licencia en sus detalles.
