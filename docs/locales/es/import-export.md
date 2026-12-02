# Importar y exportar

## Importar

*Archivo ▸ Importar…* (**Ctrl+I**) o **Importar** en la barra de herramientas. El resultado se abre como una **partitura nueva no guardada**, como texto LilyPond. Guárdalo para conservarlo. Si la partitura que tienes abierta tiene cambios no guardados, Euterpes pregunta primero.

| Tú traes | Tipos de archivos | Notas |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (comprimido) | Leer directamente. |
| MIDI | `.mid`, `.midi` | Anotado cuantizando en una cuadrícula: acordes, silencios, ligaduras a través de líneas de compás. |
| LilyPond | `.ly`, `.ily` | El texto propio del archivo, sin cambios. Debe ser UTF-8. |
| LaTeX | `.tex`, `.lytex` | El código LilyPond dentro del documento. Si contiene varias piezas, Euterpes pregunta cuál usar. |
| Un escaneo o una imagen de música impresa | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Leído por [Audiveris](https://audiveris.github.io/audiveris/). |
| Una grabación | `.wav`, `.mp3`, `.flac`, `.ogg` | Una voz transcrita; consulta [Grabaciones](#grabaciones-experimentales). |

Un archivo exportado puede incluir el texto de la partitura para volver a abrirla:
consulta [Una copia de la partitura en cada archivo](#una-copia-de-la-partitura-en-cada-archivo).
Las anotaciones separadas no se incluyen en esa copia.

### Escaneos y Audiveris (experimental)

La música impresa se lee mediante **Audiveris**, un programa gratuito (AGPL) que viene con Euterpes, con los datos con los que lee palabras en inglés: no hay nada que instalar y no se carga nada. (Ejecutando desde el código fuente, `python tools/fetch_engines.py` recupera ambos; de lo contrario, se usa un Audiveris instalado en la computadora).

Una ventana muestra qué tan lejos está la lectura. **Continuar en segundo plano** lo mueve a la barra inferior, donde puede detenerlo y donde **Abrir** lo espera cuando termine: su partitura abierta nunca se reemplaza sin que usted lo solicite. Se leen varias páginas una al lado de la otra. Una página tarda unos segundos; una partitura orquestal de unas pocas páginas de aproximadamente uno o dos minutos.

Desde un PDF que contiene sus palabras como texto, también se leen el título,
subtítulo, compositor y número de catálogo, y se vuelve a colocar una línea discontinua
*cresc.* o *dim.* que se leyó como marcas tenuto. A una parte que lleva el nombre de
una guitarra se le asigna una clave de sol con un pequeño 8, porque la música de
guitarra suena una octava por debajo de lo escrito.

Un PDF con una página en la que Audiveris se detiene, o que no puede utilizar, se lee
una página cada vez: una página fallida se vuelve a dibujar con otro tamaño y las
páginas leídas se unen, de modo que una sola página defectuosa ya no hace perder la
pieza. Los puntos de staccato aislados se consideran motas y se descartan, y una fermata
debajo de una nota sigue siendo una fermata.

El reconocimiento nunca es perfecto, y menos aún en páginas orquestales completas. Cada compás se mantiene en su tipo de compás, por lo que un valor mal leído estropea su propio compás y no el otro: lo que pasa sobre el compás se omite y lo que falta es un silencio. Lea el resultado en la página, corrija lo que esté mal en el texto (consulte [Escribir música](writing.md)) y reprodúzcalo para escuchar los errores.

### Grabaciones (experimentales)

Euterpes escucha la grabación de forma similar a como el afinador escucha el micrófono y escribe la voz única que detecta: altura de cada nota, inicio y duración. Deduce el tempo de las posiciones de las notas y la tonalidad de las alturas; usa 3/4 si las notas largas y acentuadas aparecen cada tercer pulso, o 4/4 en caso contrario, contando desde la primera nota (si una pieza empieza en anacrusa, habrá que desplazar los compases). Una nota repetida se distingue de una sostenida por su ataque. Funciona mejor con un solo instrumento o cantante a la vez; los acordes y varios instrumentos se convierten en una sola línea. El trabajo se realiza en segundo plano en este equipo. MP3, FLAC y Ogg se decodifican con miniaudio, incluido con el programa (MIT).

### Grabar en notación

También puedes tocar una pieza tú mismo. Consulta [Grabar en notación](recording.md).

## Exportar

Haga clic en **Exportar** en la barra de herramientas o abra *Archivo ▸ Exportar*. Euterpes escribe el archivo solo donde usted elija.

| Entrada de menú | Obtienes |
|---|---|
| Exportar como PDF | La partitura, grabada por el propio grabador de Euterpes, sobre el papel elegido en Opciones. |
| Exportar como imagen PNG | Igual que en la imagen. |
| Exportar como imagen JPEG | Lo mismo que una imagen JPEG. |
| Exportar como imagen SVG | Lo mismo, que un dibujo escalable. |
| Exportar como MIDI | La interpretación como un archivo MIDI estándar, con las marcas de tempo y los compases de la partitura, de modo que otro programa (o Euterpes, importándolo nuevamente) encuentra el compás y las duraciones escritas. |
| Exportar como WAV | La interpretación como audio de 16 bits. |
| Exportar como MP3 | El rendimiento es mono 192 kbit/s, 44,1 kHz MP3. |
| Exportar como MusicXML | La partitura de otros programas de notación. |
| Guardar una copia como LilyPond | El texto tal como está. |

Cuando LilyPond está instalado, también hay *Exportar como PDF/PNG/SVG con LilyPond* y una vista previa de impresión. Consulte [Grabado LilyPond](lilypond.md).

Las exportaciones normales de PDF, PNG, JPEG y SVG incluyen las anotaciones visibles.
Las exportaciones y la vista previa de LilyPond no lo hacen; Euterpes avisa antes de
omitir anotaciones. Los demás formatos y la copia incrustada de la partitura tampoco
conservan las anotaciones. Mantén el archivo lateral
`<score filename>.annotations.json` de la partitura para poder volver a
editarlas. En Android, el aviso también distingue entre anotaciones visibles y
editables; se puede desactivar en las opciones de exportación.

### Audio

WAV y MP3 se renderizan en segundo plano, con una indicación de progreso, usando el sintetizador incorporado o la [fuente de sonido](playback.md#tu-propia-fuente-de-sonido) que elijas. MP3 se codifica con LAME mediante `lameenc`, incluido con el programa (LGPL; consulta `THIRD_PARTY_NOTICES.md`); si falta, la entrada de menú lo indica.

### MusicXML

La exportación contiene notas, ligaduras, acordes, grupos irregulares, notas de adorno, voces, pentagramas de piano, claves, armaduras, tipos de compás, tempos, dinámicas, reguladores, articulaciones, letras, palabras sobre las notas, pedal de sustain, líneas divisorias, repeticiones con sus casillas de primera y segunda vez, nombres de pentagrama y todos los campos de cabecera. Las palabras bajo la música (párrafos `\markup`) y las imágenes no tienen cabida en MusicXML. Al volver a abrirlo con Euterpes, las notas y marcas recuperan su forma escrita: una dinámica o regulador en un silencio espaciador (`s`, como los que usan los pianistas entre notas) se mantiene en ese espaciador, y las notas de adorno conservan las suyas. Las repeticiones vuelven como `\repeat volta` con finales `\alternative` y se reproducen como estaban. Desde otro programa, una marca que no coincide con el inicio de una nota se coloca en un silencio espaciador.

MIDI contiene las notas, el tempo, la métrica, la tonalidad, el título, el instrumento y sonido de cada pentagrama (`midiInstrument`) y la letra; no conserva ligaduras, claves, grupos irregulares, notas de adorno ni la forma exacta de escribir las notas.

### Qué contiene cada formato

Antes de escribir un formato que no puede contener toda la partitura, Euterpes enumera lo que perdería para esta partitura: las palabras debajo de la música para MusicXML, las ligaduras y claves para MIDI, todo lo escrito para una grabación. Presione **Exportar** para continuar o **Cancelar**. Marque *No volver a decirme* para detener la lista; *Opciones ▸ General ▸ Di lo que un formato no puede contener antes de exportarlo* lo recupera.

### Una copia de la partitura en cada archivo

Cada archivo que exporta Euterpes incluye también el texto LilyPond de la partitura, en un espacio de datos privados que otros programas ignoran: un archivo adjunto llamado `score.ly` en PDF (los lectores de PDF pueden guardarlo), un bloque de texto en PNG, comentarios en JPEG, MusicXML y SVG, una pista adicional en MIDI, un bloque en WAV y una etiqueta en MP3. Al importar ese archivo recuperarás la partitura exacta, incluidos los comentarios, incluso a través de una cadena de formatos (por ejemplo, MIDI exportado, abierto, vuelto a exportar como MP3 y abierto de nuevo).

En Android, las exportaciones PDF no incluyen el texto incrustado de la partitura. La
copia incrustada en cualquiera de las dos plataformas no contiene anotaciones.

La copia lleva huella del resto del expediente. Si otro programa cambia el archivo, la copia ya no coincide y Euterpes lee el archivo de forma normal, por lo que una edición realizada en otro lugar nunca se deshace. Cualquier persona a la que le envíe el archivo también recibirá la copia; desactívelo en *Opciones ▸ General ▸ Guardar una copia de la partitura dentro de los archivos exportados*, o con `--no-copy` en la línea de comando.

### Desde scripts

Las mismas exportaciones e importaciones funcionan sin ventana: consulte [Línea de comando](command-line.md).
