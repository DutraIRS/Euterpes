# Importar y exportar

## Importar

*Archivo ▸ Importar…* (**Ctrl+I**) o **Importar** en la barra de herramientas. El resultado se abre como una **partitura nueva no guardada**, como texto LilyPond. Guárdalo para conservarlo. Si la partitura que tienes abierta tiene cambios no guardados, Euterpes pregunta primero.

| Tú traes | Tipos de archivos | Notas |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (comprimido) | Leer directamente. |
| MIDI | `.mid`, `.midi` | Anotado cuantizando en una cuadrícula: acordes, silencios, ligaduras a través de líneas de compás. |
| LilyPond | `.ly`, `.ily` | El texto propio del archivo, sin cambios. Debe ser UTF-8. |
| Látex | `.tex`, `.lytex` | El LilyPond dentro del documento. Si contiene varias piezas, Euterpes pregunta *¿Cuál?* |
| Un escaneo o una imagen de música impresa | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Leído por [Audiveris](https://audiveris.github.io/audiveris/). |
| Una grabación | `.wav`, `.mp3`, `.flac`, `.ogg` | Una voz escrita; consulte [Grabaciones](#recordings-experimental). |

Un archivo Euterpes exportado se abre sin **nada perdido**, sea cual sea su formato: consulte [Una copia de la partitura en cada archivo](#a-copy-of-the-score-in-every-file).

### Escaneos y Audiveris (experimental)

La música impresa se lee mediante **Audiveris**, un programa gratuito (AGPL) que viene con Euterpes, con los datos con los que lee palabras en inglés: no hay nada que instalar y no se carga nada. (Ejecutando desde el código fuente, `python tools/fetch_engines.py` recupera ambos; de lo contrario, se usa un Audiveris instalado en la computadora).

Una ventana muestra qué tan lejos está la lectura. **Continuar en segundo plano** lo mueve a la barra inferior, donde puede detenerlo y donde **Abrir** lo espera cuando termine: su partitura abierta nunca se reemplaza sin que usted lo solicite. Se leen varias páginas una al lado de la otra. Una página tarda unos segundos; una partitura orquestal de unas pocas páginas de aproximadamente uno o dos minutos.

Desde un PDF que contiene sus palabras como texto, también se leen el título, subtítulo, compositor y número de catálogo, y se vuelve a colocar una línea discontinua *cresc.* o *dim.* que se leyó como marcas tenuto.

El reconocimiento nunca es perfecto, y menos aún en páginas orquestales completas. Cada compás se mantiene en su tipo de compás, por lo que un valor mal leído estropea su propio compás y no el otro: lo que pasa sobre el compás se omite y lo que falta es un silencio. Lea el resultado en la página, corrija lo que esté mal en el texto (consulte [Escribir música](writing.md)) y reprodúzcalo para escuchar los errores.

### Grabaciones (experimentales)

Euterpes escucha la grabación, mientras el afinador escucha el micrófono, y escribe la única voz que escucha: el tono de cada nota, dónde comienza y cuánto dura. El tempo se encuentra desde donde caen las notas, y la clave desde las notas; los compases están en 3/4 cuando las notas largas y fuertes caen cada tercer tiempo, en caso contrario en 4/4, contado desde la primera nota (una pieza que comienza con un tiempo optimista necesita que se muevan los compases). Una nota que se toca de nuevo se distingue de otra que se mantiene por su ataque. Funciona mejor con un instrumento o un cantante a la vez; Los acordes y varios instrumentos a la vez salen como una sola línea. El trabajo ocurre en segundo plano, en esta computadora. MP3, FLAC y Ogg se decodifican mediante miniaudio, que se envía con el programa (MIT).

### Grabar en notación

También puede tocar una pieza en. Consulte [Grabar en notación](recording.md).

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
| Guarde una copia como LilyPond | El texto tal como es. |

Cuando LilyPond está instalado, también hay *Exportar como PDF/PNG/SVG con LilyPond* y una vista previa de impresión. Consulte [Grabado LilyPond](lilypond.md).

###Audio

WAV y MP3 se renderizan en segundo plano, con una nota de progreso, usando el sintetizador incorporado o el [soundfont](playback.md#your-own-soundfont) que elijas. MP3 está codificado por LAME a través de `lameenc`, que se envía con el programa (LGPL, incluido en `THIRD_PARTY_NOTICES.md`); si falta, la entrada del menú lo dice.

### MusicXML

La exportación contiene notas, ligaduras, acordes, grupos irregulares, notas de adorno, voces, pentagramas de piano, claves, claves, metros, tempo, dinámica, horquillas, articulaciones, ligaduras, letras, palabras en las notas, el pedal de sostenido, líneas de compás, repeticiones con sus corchetes volta, los nombres de los pentagramas y todos los campos de encabezado. Las palabras colocadas debajo de la música (párrafos `\markup`) y las imágenes no tienen cabida en MusicXML. Leídas nuevamente por Euterpes, las notas y marcas regresan tal como están escritas: una dinámica o horquilla en un silencio espaciador (`s`, como las escriben los pianistas entre las notas) regresa en un espaciador, y las notas de adorno conservan las suyas. Las repeticiones regresan como `\repeat volta` con sus terminaciones `\alternative` y se reproducen tal como están escritas. Desde otro programa, se establece una marca que se encuentra donde no comienza ninguna nota en un silencio espaciador.

MIDI contiene las notas, el tempo, la métrica, la clave, el título, el instrumento y sonido de cada pentagrama (`midiInstrument`) y la letra; no ligaduras, claves, grupos irregulares, notas de adorno o cómo se escriben las notas.

### Qué contiene cada formato

Antes de escribir un formato que no puede contener toda la partitura, Euterpes enumera lo que perdería para esta partitura: las palabras debajo de la música para MusicXML, las ligaduras y claves para MIDI, todo lo escrito para una grabación. Presione **Exportar** para continuar o **Cancelar**. Marque *No volver a decirme* para detener la lista; *Opciones ▸ General ▸ Di lo que un formato no puede contener antes de exportarlo* lo recupera.

### Una copia de la partitura en cada archivo.

Cada archivo que exporta Euterpes también lleva el texto LilyPond de su partitura, donde el formato mantiene datos privados y otros programas los ignoran: un archivo adjunto llamado `score.ly` en un PDF (los lectores de PDF pueden guardarlo), un fragmento de texto en PNG, comentarios en JPEG, MusicXML y SVG, una pista adicional en MIDI, un fragmento en WAV y una etiqueta en MP3. Importe dicho archivo y obtendrá su puntuación exactamente, con comentarios y todo, incluso a través de una cadena de formatos (un MIDI exportado, abierto, exportado como MP3 y abierto de nuevo).

La copia lleva huella del resto del expediente. Si otro programa cambia el archivo, la copia ya no coincide y Euterpes lee el archivo de forma normal, por lo que una edición realizada en otro lugar nunca se deshace. Cualquier persona a la que le envíe el archivo también recibirá la copia; desactívelo en *Opciones ▸ General ▸ Guardar una copia de la partitura dentro de los archivos exportados*, o con `--no-copy` en la línea de comando.

### De guiones

Las mismas exportaciones e importaciones funcionan sin ventana: consulte [Línea de comando](command-line.md).
