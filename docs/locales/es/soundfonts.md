# Tus propias fuentes de sonido

Euterpes reproduce con un pequeño sintetizador incorporado y no necesita nada más. Si quieres un sonido más natural, descarga una de las tres fuentes de sonido gratuitas desde Opciones o añade cualquier archivo SoundFont 2 (`.sf2`). El programa no incluye ninguna y solo descarga una cuando la solicitas.

## Desde el instalador

El instalador de Windows tiene una página de Sonido que ofrece una de estas tres fuentes gratuitas General MIDI, o ninguna:

| Opción | Fuente de sonido | Tamaño | Licencia |
|---|---|---|---|
| Ninguna | el sintetizador incorporado | nada que descargar | |
| Ligera | TimGM6mb | unos 6 MB | GPL 2 |
| Estándar (recomendada) | GeneralUser GS 2.0.3 | unos 32 MB | licencia GeneralUser GS |
| Mejor | MuseScore General | unos 216 MB | MIT |

El archivo se descarga durante la instalación, con una barra de progreso, desde una dirección que identifica una versión concreta. Se comprueba con la suma SHA-256 de esa versión y se rechaza si no coincide. Se guarda en la carpeta `Soundfonts` de los datos locales de Euterpes, se selecciona para la música y el tono del afinador (su piano de cola) y aparece entre las fuentes instaladas en Opciones. Si la descarga falla o se cancela, Euterpes se instala con su sintetizador incorporado.

Una instalación silenciosa no descarga nada salvo que se solicite: `/SOUNDFONT=light`, `standard` o `best`.

## Descargar una desde Opciones

Abre Opciones y busca Sonido. En *Fuentes de sonido gratuitas para descargar* aparecen las tres opciones del instalador (Light, Standard y Best, como en la tabla anterior), cada una con su tamaño y licencia.

Debajo, en *Solo por diversión*, hay otras de juego que el instalador no ofrece:

| Fuente de sonido | Tamaño | Licencia | Qué es |
|---|---|---|---|
| Chiptune: THV bChipFreak | unos 1 MB | CC BY 4.0, Jayvee Enaguas | estilo 8 bits, cada instrumento General MIDI como ondas cuadradas, de sierra y de ruido (en desarrollo) |
| Toy keyboard: Hi-Fi Toy Keyboard | unos 9 MB | CC0 | un arpa, acordeón, flauta, celesta y más de juguete |
| Cartoon: LibreAnimals | unos 1 MB | CC0 | unos pocos sonidos de juegos de dibujos: piano, marimba, arpa submarina, coro |

No sirven para cualquier pieza (la de dibujos tiene cuatro instrumentos y las otras omiten algunos instrumentos General MIDI, que entonces suenan como piano).

- **Descargar** la obtiene, con una barra de progreso y un botón **Cancelar**, desde la misma dirección fija del instalador; solo la conserva si su suma SHA-256 es correcta. Empieza a usarla de inmediato para la música (su piano de cola) y el botón pasa a mostrar *En uso*.
- **Usar** vuelve a una fuente descargada anteriormente sin descargarla de nuevo. Cambiar de fuente nunca elimina las demás.
- **Eliminar** la quita del equipo, previa confirmación. Si estaba en uso, el sintetizador incorporado toma el relevo.

Las fuentes descargadas se guardan en la carpeta `Soundfonts` de los datos locales de Euterpes, junto a cualquier copia que hayas añadido, y también aparecen en *Fuentes de sonido instaladas*. **Abrir la carpeta de fuentes de sonido** muestra esa carpeta, donde puedes ver los archivos o colocar otros manualmente.

## Añadir una

Puedes añadir cualquier archivo SoundFont 2, venga de donde venga.

Abre Opciones y busca Sonido.

1. Pulsa **Añadir una fuente de sonido** y elige un archivo `.sf2`. Marca primero *Guardar una copia en la carpeta propia del programa* si quieres copiarlo a `Soundfonts`, en la carpeta de datos local de Euterpes; si no, permanece en su ubicación y se lee desde allí.
2. Se muestran los presets del archivo (nombre, banco y programa). El primero se usa inmediatamente para la música.
3. Elige *Sonido de la música* y *Sonido del tono del afinador* en las listas. El tono del afinador es sencillo salvo que elijas un preset. Un preset con una muestra en bucle mantiene el tono tanto como quieras; una muestra de una sola reproducción, como un tambor, suena una vez.
4. Las fuentes aparecen en *Tus fuentes de sonido*, cada una con **Usar** o **En uso** (la activa aparece en negrita) y **Eliminar**. **Eliminar** quita una copia creada por Euterpes, previa confirmación; si el archivo se mantiene en su ubicación original, solo desaparece de la lista. Tu archivo original nunca se elimina. *Sintetizador incorporado*, en la misma lista, deja de usar una fuente sin eliminar el archivo.

Los cambios surten efecto de inmediato, sin reiniciar el sonido. Si el archivo no se puede leer (porque está dañado, no es SoundFont 2, se movió o se eliminó), Opciones muestra el motivo y usa el sintetizador incorporado.

## Compatibilidad

Se admiten presets e instrumentos, rangos de tono y velocidad, tono fundamental y afinación, bucles, envolvente de volumen (retardo, ataque, mantenimiento, caída, sostenimiento y liberación) y atenuación. No se admiten filtros, moduladores, efectos, panorámica ni archivos SoundFont 3 (comprimidos). Las muestras se leen del archivo la primera vez que se reproducen, por lo que un archivo grande consume poca memoria.

## Exportaciones

Las exportaciones WAV y MP3, la primera escucha de una pieza de la biblioteca y `render --soundfont` de la línea de comandos usan el preset elegido para la música (la línea de comandos usa únicamente el archivo que indiques). El clic del metrónomo siempre usa el sintetizador incorporado.

## Privacidad

No se envía nada a ningún sitio. La ruta del archivo se conserva en las preferencias de este equipo. Una descarga, desde el instalador o desde Opciones y solo cuando la eliges, obtiene únicamente el archivo desde su origen (GitHub para las fuentes ligera y estándar; el espejo de MuseScore en OSU Open Source Lab para la mejor).
