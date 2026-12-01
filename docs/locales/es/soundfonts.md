# Tu propio soundfonts

Euterpes toca con un pequeño sintetizador incorporado y no necesita nada más. Si quieres más
sonido natural, descargue uno de los tres soundfonts gratuitos desde Opciones o traiga cualquier SoundFont 2
(`.sf2`) archivo que tienes. El programa no incluye ninguno y descarga uno solo cuando lo solicitas.

## Desde el instalador

El instalador de Windows tiene una página de Sonido que ofrece uno de los tres General MIDI soundfonts gratuitos,
o ninguno:

| Elección | Soundfont | Tamaño | Licencia |
|---|---|---|---|
| Ninguno | el sintetizador incorporado | nada que descargar | |
| Luz | TimGM6mb | alrededor de 6 MB | GPL 2 |
| Estándar (recomendado) | Usuario general GS 2.0.3 | alrededor de 32 MB | Licencia GS de usuario general |
| Mejor | MusePuntuación General | alrededor de 216 MB | MIT |

El archivo se descarga durante la instalación, con una barra de progreso, desde una dirección que nombra uno
versión fija y verificada con la suma de verificación SHA-256 de esa versión; un archivo que no
Se rechaza el partido. Se guarda en la carpeta `Soundfonts` de datos locales de Euterpes, elegida para el
música y el tono del sintonizador (su piano de cola), y aparecen en soundfonts instalado en Opciones.
Si la descarga falla o se cancela, Euterpes se instala con su sintetizador incorporado.

Una instalación silenciosa no descarga nada a menos que se le solicite: `/SOUNDFONT=light`, `standard` o `best`.

## Descargando uno desde Opciones

Abra Opciones y busque Sonido. En *Descarga gratuita de soundfonts* se encuentran los tres archivos del instalador.
(Light, Standard y Best, como en la tabla superior), cada uno con su tamaño y licencia.

- **Descargar** lo recupera, con una barra de progreso y **Cancelar**, desde la misma dirección fija que el
  instalador y lo conserva sólo si su suma de comprobación SHA-256 es correcta. Reproduce la música a la vez.
  (su piano de cola); el botón luego dice *En uso*.
- **Usar** vuelve a uno descargado anteriormente, sin descargar nada nuevamente. Cambiando nunca
  elimina los demás.
- **Delete** lo elimina de la computadora, después de preguntar. Si estaba reproduciendo, el sintetizador incorporado
  se hace cargo.

Los soundfonts descargados se guardan en la carpeta `Soundfonts` de datos locales de Euterpes, junto a cualquier
copia que agregó y también aparecen en Instalado soundfonts. **Abra la carpeta soundfonts**
muestra esa carpeta, para ver los archivos o poner otros ahí a mano.

## Agregar uno

Cualquier archivo SoundFont 2 que tengas es bienvenido, desde donde lo hayas encontrado.


Abra Opciones y busque Sonido.

1. Presione Agregar un soundfont y elija un archivo `.sf2`. Marque "Guardar una copia en el archivo propio de este programa".
   carpeta" primero si desea copiar el archivo a `Soundfonts` en la carpeta de datos local de Euterpes;
   de lo contrario, permanece donde está y se lee desde allí.
2. Se enumeran los ajustes preestablecidos en el archivo (nombre, banco, programa). El primero toca la música en
   una vez.
3. Elija "Sonido de la música" y "Sonido del tono del sintonizador" de las listas. el sintonizador
   El tono es el tono de afinación simple a menos que elija un preajuste. Un preset con una muestra en bucle mantiene el
   tono durante el tiempo que desee; una muestra de un solo disparo (un tambor, por ejemplo) suena una vez.
4. Su soundfonts aparece en "Su soundfonts", cada uno con **Uso** o **En uso** (el que se reproduce está en negrita) y **Delete**. Delete elimina una copia que hizo Euterpes, después de preguntar; un archivo mantenido en su lugar sólo sale de la lista. Su archivo original nunca se elimina. El "sintetizador incorporado" en la misma lista deja de usar un soundfont y conserva el archivo.

Los cambios surten efecto de inmediato, sin reiniciar el sonido. Si el archivo no se puede leer (dañado,
no es un archivo SoundFont 2, movido o eliminado), Opciones dice por qué y el sintetizador incorporado reproduce.

## ¿Qué es compatible?

Presets e instrumentos, rangos de clave y velocidad, clave fundamental y afinación, bucles, volumen
envolvente (retardo, ataque, retención, decaimiento, sostenido, liberación) y atenuación. Filtros, moduladores,
efectos, panorámica y archivos SoundFont 3 (comprimidos) no son compatibles. Se leen muestras del
archivo cuando se reproduce por primera vez, por lo que un archivo grande consume poca memoria.

## Exportaciones

Exportación WAV y MP3, la primera escucha de una pieza en la biblioteca y la línea de comando
Todos los `render --soundfont` usan el ajuste preestablecido elegido para la música (la línea de comando usa solo el
archivo que nombre). El clic del metrónomo es siempre el incorporado.

## Privacidad

No se envía nada a ninguna parte. La ruta a su archivo se mantiene en sus preferencias en esta computadora.
Una descarga, desde el instalador o desde Opciones y solo cuando eliges una, solo recupera el
archivo desde donde se publica
(GitHub para los ligeros y estándar, el espejo MuseScore en OSU Open Source Lab para los
el mejor).
