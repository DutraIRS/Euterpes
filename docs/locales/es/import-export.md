# Importar y exportar

## Importar

*Archivo ▸ Importar…* (**Ctrl+I**) o **Importar** en la barra de herramientas. El resultado se abre como una **partitura nueva no guardada**, como texto LilyPond. Guárdala para conservarla. Si la partitura que tienes abierta tiene cambios no guardados, Euterpes pregunta primero.

También puedes arrastrar un archivo desde el Explorador o un gestor de archivos hasta la ventana: un archivo LilyPond se abre, y cualquier otro archivo de la tabla siguiente se importa.

| Tú traes | Tipos de archivos | Notas |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (comprimido) | Se lee directamente. |
| MEI | `.mei` o `.xml` | Los pentagramas, notas, acordes, silencios, alteraciones, ligaduras de prolongación y de expresión, quiálteras, armaduras, claves, indicaciones de compás, tempo, dinámicas, reguladores, articulaciones, palabras, letra, repeticiones y casillas de primera y segunda vez. Cada `mdiv` es una pieza aparte. |
| ABC | `.abc` | Todas las melodías de un cancionero: títulos, compositor, compás, duración unitaria, tempo, tonalidad y modo, notas, ritmos con puntillo abreviados (*broken rhythm*), acordes, ligaduras de prolongación y de expresión, quiálteras, apoyaturas, decoraciones, repeticiones con finales numerados, letra (`w:`) y voces (`V:`), cada voz en su propio pentagrama. Los cifrados de acorde y las superposiciones de voces (`&`) se omiten. Si el archivo contiene varias melodías, Euterpes pregunta *¿Cuál?* |
| MIDI | `.mid`, `.midi` | Se escribe en notación cuantizando a una cuadrícula: acordes, silencios, ligaduras que cruzan barras de compás. |
| LilyPond | `.ly`, `.ily` | El texto propio del archivo, sin cambios. Debe ser UTF-8. |
| LaTeX | `.tex`, `.lytex` | El código LilyPond dentro del documento. Si contiene varias piezas, Euterpes pregunta *¿Cuál?* |
| Un PDF hecho por un programa de música | `.pdf` | Se lee a partir de sus propios signos, en segundos, cuando lo hizo LilyPond, Sibelius o Euterpes. Un PDF que imprime varias partes una tras otra, cada una bajo el título, pregunta *¿Cuál?* Los demás se leen como escaneos. |
| Un escaneo o una imagen de música impresa | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Leído por [homr](https://github.com/liebharc/homr). |
| Una grabación | `.wav`, `.mp3`, `.flac`, `.ogg` | Una voz transcrita; consulta [Grabaciones](#grabaciones-experimentales). |

Un archivo exportado puede incluir el texto de la partitura para volver a abrirla:
consulta [Una copia de la partitura en cada archivo](#una-copia-de-la-partitura-en-cada-archivo).
Las anotaciones separadas no se incluyen en esa copia.

### Escaneos y homr (experimental)

La música impresa se lee mediante **homr**, un programa gratuito (AGPL) que viene con Euterpes junto con los modelos con los que lee: no hay nada que instalar y no se sube nada a ningún sitio. Lee las notas y las indicaciones. Un lector de texto que también viene incluido (RapidOCR, Apache 2.0, con sus modelos; tampoco hay nada que instalar ni se sube nada) lee las palabras que hay encima del primer pentagrama de la primera página: el título, el compositor, un número de catálogo, un subtítulo y la palabra de tempo (*Allegretto*). En cada página lee también las palabras escritas encima, debajo y entre los pentagramas (*dolce*, *cresc.*, *poco rit.*, *a tempo*) y pone cada una en la nota donde empieza. Euterpes encuentra también los reguladores, de crescendo y de decrescendo, y pone cada uno desde la nota donde empieza hasta la nota donde termina, también cuando pasa de una línea a la siguiente. Lee también el pedal de resonancia: *Ped.* donde se pisa y la estrella donde se suelta. Lee también las digitaciones, las cifras puestas encima y debajo de las notas, y da cada una a su nota, encima o debajo de ella; un número de compás o de página no se toma por una. Las frases impresas bajo la música, sus notas al pie, se ponen después de ella como texto, y una instrucción impresa sobre el primer pentagrama, antes: ambas son bloques `\markup` en el archivo, fuera del `\score`, como los imprime LilyPond. El pie de la página, la línea de copyright y el número de plancha, se deja fuera. Una página de un método que termina un ejercicio y empieza el siguiente se lee como dos partituras, una tras otra en el archivo como las imprime un libro, con el número del nuevo ejercicio y su instrucción entre ellas como bloques `\markup`, el número en negrita y centrado, la instrucción justificada; la segunda partitura lleva la tonalidad, el compás y las claves vigentes, y su primera línea está donde la tiene la página. Las líneas de la página se conservan: cada línea de música después de la primera empieza con un `\break`, y cada página después de la primera con un `\pageBreak`, de modo que la partitura se dispone como estaba la página. También se leen de la página los tipos de barra de compás: una doble barra, una barra final y las barras de una repetición con sus puntos, cada una escrita donde un compás termina en ella; homr lee las repeticiones y se le escapan casi todas las dobles barras. También se lee la disposición de la página: la hoja y el tamaño del pentagrama a partir de la resolución de la imagen (las páginas de un PDF se dibujan a 300 ppp; una imagen tuya dice su resolución en su archivo, o no tiene ninguna, y entonces solo se conservan las distancias en la página), los márgenes a partir de los pentagramas, dónde está cada línea (`line-break-system-details`, con la distancia entre los pentagramas de una línea) y dónde están sus barras de compás (`\euterpes-bars`, véase [score-text.md](score-text.md)), para que la partitura convertida se grabe como estaba la página. De una imagen no se leen la letra ni los nombres de los instrumentos. (Si ejecutas desde el código fuente, `python tools/fetch_engines.py` descarga los modelos).

Una ventana muestra cuánto lleva leído. **Continuar en segundo plano** lo pasa a la barra inferior, donde puedes detenerlo y donde **Abrir** te espera cuando termina: tu partitura abierta nunca se sustituye sin que lo pidas. Una página tarda entre quince y treinta segundos.

De un PDF que contiene sus palabras como texto, también se leen el título,
el subtítulo, el compositor y el número de catálogo, y se restituye una línea discontinua de
*cresc.* o *dim.* que se había leído como marcas de tenuto. A una parte que lleva el nombre de
una guitarra se le asigna una clave de sol con un pequeño 8, porque la música de
guitarra suena una octava por debajo de lo escrito.

Cuando se ha leído una página, Euterpes nombra los compases que conviene comparar con ella: aquellos en los que un pentagrama tiene un momento sin nota ni silencio, cosa que una página impresa nunca deja, y aquellos que contienen más de lo que dice el compás indicado. Algo en ellos probablemente se leyó mal; un compás que no se nombra también puede contener un error.

El mismo aviso en la barra inferior nombra las páginas que dieron menos de lo que contienen: *No se leyó música en la página 2 de piece.pdf.* para una página que se dejó fuera, y *La página 2 de piece.pdf se leyó solo en parte: pueden faltar algunas de sus palabras o signos.* para una página en la que falló un lector de sus palabras o signos.

Un PDF se lee página a página, y las páginas leídas se unen: una página en la que homr
no encuentra música, como una portada, se deja fuera, y las demás se conservan. Los puntos de staccato se conservan, salvo un punto suelto en cualquiera de los extremos de una ligadura de expresión, que es la punta de la ligadura leída por error como punto; un calderón
debajo de una nota sigue siendo un calderón.

El reconocimiento nunca es perfecto, y menos aún en páginas orquestales completas. Cada compás se ajusta a su indicación de compás, así que un valor mal leído estropea su propio compás y ningún otro: lo que sobra del compás se omite y lo que falta se completa con un silencio. Cuando la mayoría de los compases de una sección suman un compás distinto del leído, se toma ese; una página impresa sin barras de compás conserva entera cada línea impresa, sin barras ni indicaciones de compás. Compara el resultado con la página, corrige en el texto lo que esté mal (consulta [Escribir música](writing.md)) y reprodúcelo para oír los errores.

### Grabaciones (experimentales)

Euterpes escucha la grabación, igual que el afinador escucha el micrófono, y escribe la única voz que oye: la altura de cada nota, dónde empieza y cuánto dura. Deduce el tempo de dónde caen las notas y la tonalidad de las notas; usa 3/4 si las notas largas y fuertes caen cada tres tiempos, o 4/4 en caso contrario, contando desde la primera nota (si una pieza empieza en anacrusa, habrá que desplazar los compases). Una nota repetida se distingue de una sostenida por su ataque. Funciona mejor con un solo instrumento o cantante cada vez; los acordes y varios instrumentos se convierten en una sola línea. Se transcriben los primeros veinte minutos. El trabajo se realiza en este equipo, en la misma ventana que un escaneo: muestra cuánto se ha escuchado, **Continuar en segundo plano** lo pasa a la barra inferior y **Cancelar** lo detiene. MP3, FLAC y Ogg se decodifican con miniaudio, incluido con el programa (MIT).

### Grabar en notación

También puedes tocar una pieza tú mismo. Consulta [Grabar en notación](recording.md).

## Exportar

Pulsa **Exportar** en la barra de herramientas o abre *Archivo ▸ Exportar*. Euterpes escribe el archivo solo donde tú elijas.

| Entrada de menú | Obtienes |
|---|---|
| Exportar como PDF | La partitura, dibujada por el motor de grabado propio de Euterpes, sobre la hoja que fija el `\paper` del archivo o, si no, sobre el papel elegido en Opciones. |
| Exportar como imagen PNG | Lo mismo, como imagen. |
| Exportar como imagen JPEG | Lo mismo, como imagen JPEG. |
| Exportar como imagen SVG | Lo mismo, como dibujo escalable. |
| Exportar como MIDI | La interpretación como archivo MIDI estándar, con las indicaciones de tempo y de compás de la partitura, para que otro programa (o Euterpes, al volver a importarlo) encuentre el compás y las duraciones escritas. |
| Exportar como WAV | La interpretación como audio de 16 bits. |
| Exportar como FLAC | Las mismas muestras, comprimidas sin pérdida en cerca de la mitad de espacio, con el codificador propio del programa. |
| Exportar como MP3 | La interpretación como MP3 mono a 192 kbit/s y 44,1 kHz. |
| Exportar como Ogg Vorbis | La interpretación como Ogg Vorbis, un formato abierto y ligero que leen los reproductores libres, con cerca de una sexta parte del tamaño del WAV. |
| Exportar como MusicXML | La partitura para otros programas de notación. |
| Guardar una copia como LilyPond | El texto tal como está. |

Cuando LilyPond está instalado, también hay *Exportar como PDF/PNG/SVG con LilyPond* y una vista previa de impresión. Consulta [Grabado LilyPond](lilypond.md).

De un archivo con varias partituras (`\book`), la aplicación muestra y exporta la primera;
[`euterpes-cli export`](command-line.md) las imprime todas en un PDF.

Las exportaciones normales de PDF, PNG, JPEG y SVG incluyen las anotaciones visibles.
Las exportaciones y la vista previa de LilyPond no lo hacen; Euterpes avisa antes de
omitir anotaciones. Los demás formatos y la copia incrustada de la partitura tampoco
conservan las anotaciones. Conserva el archivo auxiliar
`.annotations.json` de la partitura para poder volver a
editarlas. En Android, el aviso también distingue entre anotaciones visibles y
editables; se puede desactivar en las opciones de exportación.

### Audio

WAV, FLAC, MP3 y Ogg Vorbis se generan en segundo plano, con una indicación de progreso, usando el sintetizador interno o el [soundfont](playback.md#tu-propio-soundfont) que elegiste. FLAC lo escribe el propio programa (solo con numpy, mono de 16 bits, con las muestras exactamente como las contiene el WAV). MP3 se codifica con LAME mediante `lameenc`, y Ogg Vorbis con libsndfile mediante `soundfile`; ambos vienen con el programa (LGPL; consulta `THIRD_PARTY_NOTICES.md`), y si falta uno, su entrada de menú lo indica.

### MusicXML

La exportación contiene notas, ligaduras de prolongación, acordes, quiálteras, apoyaturas, voces, pentagramas de piano, armaduras, claves, indicaciones de compás, tempo, dinámicas, reguladores, articulaciones, ligaduras de expresión, letra, palabras en las notas, el pedal de resonancia, barras de compás, repeticiones con sus casillas de primera y segunda vez, nombres de pentagrama y todos los campos de cabecera. Las palabras bajo la música (párrafos `\markup`) y las imágenes no tienen cabida en MusicXML. Al volver a abrirlo con Euterpes, las notas y marcas recuperan su forma escrita: una dinámica o regulador en un silencio espaciador (`s`, como los que usan los pianistas entre notas) se mantiene en ese espaciador, y las apoyaturas conservan las suyas. Las repeticiones vuelven como `\repeat volta` con finales `\alternative` y se reproducen como estaban. Desde otro programa, una marca que no coincide con el inicio de una nota se coloca en un silencio espaciador.

MIDI contiene las notas, el tempo, el compás, la tonalidad, el título, el instrumento y el sonido de cada pentagrama (`midiInstrument`) y la letra; no las ligaduras de expresión, las claves, las quiálteras, las apoyaturas ni cómo se escriben las notas.

### Qué contiene cada formato

Antes de escribir un formato que no puede guardar toda tu partitura, Euterpes enumera lo que se perdería en esta partitura: el texto bajo la música en MusicXML, las ligaduras de expresión y las claves en MIDI, todo lo escrito en una grabación. Pulsa **Exportar** para continuar, o **Cancelar**. Marca *No volver a avisarme* para dejar de ver la lista; *Opciones ▸ General ▸ Avisar de lo que un formato no guarda antes de exportar a él* la vuelve a activar.

### Una copia de la partitura en cada archivo

Cada archivo que exporta Euterpes incluye también el texto LilyPond de la partitura, en un espacio de datos privados que otros programas ignoran: un archivo adjunto llamado `score.ly` en PDF (los lectores de PDF pueden guardarlo), un bloque de texto en PNG, comentarios en JPEG, MusicXML y SVG, una pista adicional en MIDI, un bloque en WAV, un comentario en FLAC y Ogg Vorbis, y una etiqueta en MP3. Al importar ese archivo recuperarás la partitura exacta, incluidos los comentarios, incluso a través de una cadena de formatos (por ejemplo, MIDI exportado, abierto, vuelto a exportar como MP3 y abierto de nuevo).

En Android, las exportaciones PDF no incluyen el texto incrustado de la partitura. La
copia incrustada en cualquiera de las dos plataformas no contiene anotaciones.

La copia lleva una huella del resto del archivo. Si otro programa cambia el archivo, la copia ya no coincide y Euterpes lee el archivo de la forma normal, así que una edición hecha en otro sitio nunca se deshace. Cualquier persona a la que envíes el archivo también recibe la copia; desactívala en *Opciones ▸ General ▸ Guardar una copia de la partitura dentro de los archivos exportados*, o con `--no-copy` en la línea de comandos.

### Desde scripts

Las mismas exportaciones e importaciones funcionan sin ventana: consulta [Línea de comandos](command-line.md).
