# Tus propios soundfonts

Euterpes suena con un pequeño sintetizador interno y no necesita nada más. Si quieres un sonido más natural, descarga uno de los soundfonts gratuitos que ofrece Opciones o añade cualquier archivo SoundFont 2 (`.sf2`) que tengas. El programa no incluye ninguno y solo descarga uno cuando lo pides.

## Desde el instalador

El instalador de Windows tiene una página Sound que ofrece uno de estos tres soundfonts General MIDI gratuitos, o ninguno. La página Sound del instalador solo está en inglés, así que aquí sus opciones se nombran tal como las muestra:

| Opción | Soundfont | Tamaño | Licencia |
|---|---|---|---|
| None | el sintetizador interno | nada que descargar | |
| Light | TimGM6mb | unos 6 MB | GPL 2 |
| Standard (recommended) | GeneralUser GS 2.0.3 | unos 32 MB | licencia GeneralUser GS |
| Best | MuseScore General | unos 216 MB | MIT |

El archivo se descarga durante la instalación, con una barra de progreso, desde una dirección fija, y se comprueba con la suma SHA-256 de una versión conocida; si no coincide, se rechaza. Se guarda en la carpeta `Soundfonts` de los datos locales de Euterpes, se selecciona para la música y el tono del afinador (su piano de cola) y aparece en *Tus soundfonts*, en Opciones. Si la descarga falla o se cancela, Euterpes se instala con su sintetizador interno.

Una instalación silenciosa no descarga nada salvo que se pida: `/SOUNDFONT=light`, `standard` o `best`.

## Descargar uno desde Opciones

Abre Opciones y busca Sonido. En *Soundfonts gratuitos para descargar* aparecen los tres del instalador (Ligero, Estándar y Superior; en la tabla anterior, Light, Standard y Best), cada uno con su tamaño y licencia.

Debajo, en *Solo por diversión*, hay otros juguetones que el instalador no ofrece:

| Soundfont | Tamaño | Licencia | Qué es |
|---|---|---|---|
| Chiptune: THV bChipFreak | alrededor de 1 MB | CC BY 4.0, Jayvee Enaguas | estilo 8 bits, cada instrumento General MIDI como ondas cuadradas, de sierra y de ruido (en desarrollo) |
| Toy keyboard: Hi-Fi Toy Keyboard | unos 9 MB | CC0 | un arpa, acordeón, flauta, celesta y más de juguete |
| Cartoon: LibreAnimals | alrededor de 1 MB | CC0 | unos pocos sonidos de juegos de dibujos: piano, marimba, arpa submarina, coro |

No sirven para cualquier pieza (el de dibujos tiene cuatro instrumentos, y los otros omiten algunos instrumentos General MIDI, que entonces suenan como piano).

- **Descargar** lo obtiene, con una barra de progreso y un botón **Cancelar**, desde una dirección fija (para los tres del instalador, la del propio instalador), y solo lo conserva si su suma SHA-256 es correcta. Empieza a tocar la música de inmediato (con su piano de cola) y el botón pasa a mostrar *En uso*.
- **Usar** vuelve a uno descargado antes, sin descargar nada de nuevo. Cambiar nunca elimina los demás.
- **Eliminar** lo quita del ordenador, previa confirmación. Si estaba sonando, el sintetizador interno toma el relevo.

Los soundfonts descargados se guardan en la carpeta `Soundfonts` de los datos locales de Euterpes, junto a cualquier copia que hayas añadido, y también aparecen en *Tus soundfonts*. **Abrir la carpeta de soundfonts** muestra esa carpeta, donde puedes ver los archivos o poner otros a mano.

## Añadir uno

Cualquier archivo SoundFont 2 que tengas es bienvenido, venga de donde venga.

Abre Opciones y busca Sonido.

1. Pulsa *Añadir un soundfont…* y elige un archivo `.sf2`. Marca primero *Guardar una copia en la carpeta propia del programa* si quieres copiarlo a `Soundfonts`, en la carpeta de datos local de Euterpes; si no, permanece en su ubicación y se lee desde allí.
2. Se muestran los presets del archivo (nombre, banco y programa). El primero se usa inmediatamente para la música.
3. Elige *Sonido de la música* y *Sonido del tono del afinador* en las listas, y pulsa **Aplicar** o **Aceptar**. El tono del afinador toma el mismo preset que la música cuando se añade o se usa un soundfont; elige otro, o *Tono de afinación sencillo*, en su lista. Un preset con una muestra en bucle mantiene el tono tanto como quieras; una muestra de una sola reproducción, como un tambor, suena una vez.
4. Tus soundfonts aparecen en *Tus soundfonts*, cada uno con **Usar** o **En uso** (el que suena aparece en negrita) y **Eliminar** o **Eliminar de la lista**. **Eliminar** quita una copia creada por Euterpes, previa confirmación; **Eliminar de la lista** olvida un archivo que se usa donde está y deja el archivo allí. Tu archivo original nunca se elimina. *Sintetizador interno*, en la misma lista, deja de usar un soundfont y conserva el archivo.

Añadir, **Usar**, **Eliminar** y **Eliminar de la lista** surten efecto de inmediato, sin esperar a **Aplicar** y sin reiniciar el sonido. Si el archivo no se puede leer (porque está dañado, no es un archivo SoundFont 2, se movió o se eliminó), Opciones indica el motivo y suena el sintetizador interno.

## Compatibilidad

Se admiten presets e instrumentos, rangos de teclas y de velocidad, nota raíz y afinación, bucles, envolvente de volumen (retardo, ataque, mantenimiento, caída, sostenimiento y liberación) y atenuación. No se admiten filtros, moduladores, efectos, panorámica ni archivos SoundFont 3 (comprimidos). Las muestras se leen del archivo la primera vez que se reproducen, por lo que un archivo grande consume poca memoria.

## Exportaciones

Las exportaciones WAV, FLAC, MP3 y Ogg Vorbis, el audio de una pieza añadida a la biblioteca y `render --soundfont` de la línea de comandos usan el preset elegido para la música (la línea de comandos usa únicamente el archivo que indiques). El clic del metrónomo siempre es el del sintetizador interno.

## Privacidad

No se envía nada a ningún sitio. La ruta de tu archivo se guarda en tus preferencias, en este ordenador. Una descarga, desde el instalador o desde Opciones y solo cuando eliges uno, se limita a obtener el archivo desde donde está publicado (GitHub para Light y Standard, el teclado de juguete y el de dibujos; el espejo de MuseScore en OSU Open Source Lab para Best, e Internet Archive para el chiptune).

## En Android

*Opciones ▸ Sonido* del teléfono añade cualquier archivo SoundFont 2 y descarga la misma lista, cada uno comprobado con su SHA-256. La partitura suena con el sonido elegido una vez que el teléfono la ha renderizado; el tono del afinador sigue siendo el sencillo. Consulta [Euterpes en Android](android.md).
