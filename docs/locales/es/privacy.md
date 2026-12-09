# Privacidad

## Qué sale de tu ordenador

**Nada, aparte de una pequeña comprobación de actualizaciones y las descargas que pidas.** Euterpes no tiene cuentas, ni telemetría ni anuncios, y no carga nada de internet mientras trabajas. Estas son todas las solicitudes de red que puede hacer:

| Cuándo | Euterpes contacta con | Qué se envía |
|---|---|---|
| Unos 4 segundos después de iniciarse (se puede desactivar) | `https://dutrairs.github.io/Euterpes/version.json` | Una solicitud HTTPS de ese archivo, con la cabecera `User-Agent: Euterpes/<version>`. Ni partituras, ni ajustes, ni identificadores. Si falla, no se muestra nada. |
| Pulsas un enlace web, **Donar**, *Ayuda ▸ Documentación* o **Descargar** en el aviso de actualización | Tu navegador web abre la página | Nada de Euterpes. |
| Eliges **Informar en GitHub…** en la ventana de error | Tu navegador web abre un formulario de incidencia nuevo y vacío, con un título | Nada hasta que pegues el informe y lo envíes tú. |
| Durante la instalación, si elegiste un soundfont en la página Sound del instalador | GitHub, o el espejo de MuseScore en OSU Open Source Lab para Best | Una descarga HTTPS de ese archivo. Nada sobre ti ni sobre tu ordenador. |
| Pulsas **Descargar** junto a un soundfont gratuito en *Opciones ▸ Sonido* | Las direcciones del instalador para sus tres; GitHub o Internet Archive para los más lúdicos | Una descarga HTTPS de ese archivo, con la cabecera `User-Agent: Euterpes/<version>`, que solo se conserva si su suma SHA-256 es correcta. Nada sobre ti ni sobre tu ordenador. |
| Añades un bloque de texto LaTeX, no se encuentra ningún programa LaTeX y aceptas descargar Tectonic (Windows) | GitHub, para una versión fija de Tectonic | Una descarga HTTPS, que solo se conserva si su suma SHA-256 es correcta. La primera vez que Tectonic compone un bloque, descarga él mismo de internet los paquetes TeX que necesita. |

Para desactivar la comprobación de actualizaciones, desmarca *Ayuda ▸ Buscar actualizaciones al iniciar* (o la misma casilla en Opciones). Entonces Euterpes no hace ninguna solicitud de red por su cuenta.

En Android no hay comprobación de actualizaciones: la aplicación solo sale a internet para descargar un soundfont que elijas en *Opciones ▸ Sonido*, y sus enlaces web se abren en tu navegador.

LilyPond, homr, su lector de texto, un programa LaTeX y tu soundfont se ejecutan o se leen **en este ordenador**. Su trabajo nunca se sube a ningún sitio.

## El micrófono

El micrófono solo se abre mientras escuchan el afinador, la práctica (con sus ejercicios) o la grabación. El sonido se analiza a medida que llega, para encontrar la altura, y **nunca se envía** ni se escribe en los registros. Se guarda en un único caso: si marcas **Grabar esta sesión** en la página Práctica y tocas con el micrófono. La grabación se queda entonces en `Documents\Euterpes\Recordings` hasta que la elimines, en *Grabaciones…* o a mano. Grabar en notación guarda las notas que tocaste solo en memoria; la partitura que se escribe con ellas la guardas o la descartas tú.

Dos interruptores de la barra inferior mandan sobre todo lo demás: el del **micrófono** lo mantiene cerrado lo pida quien lo pida, y el del **sonido** silencia todo el programa. Se recuerdan.

## Dónde residen tus datos

| Qué | Dónde |
|---|---|
| Tus partituras | En la ubicación donde las guardes. |
| En Android, una partitura con cambios sin guardar | El almacenamiento privado de la aplicación, excluido de las copias de seguridad, hasta que la guardes o la descartes. |
| La biblioteca: LilyPond, MIDI, PDF, audio y `metadata.json` para cada pieza | La carpeta que elegiste, por defecto *Documentos\Euterpes\Library*. |
| Preferencias y progreso de la aventura | El registro, bajo `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| Qué practicar después | `practice-progress.json` en `%LOCALAPPDATA%\Euterpes`. Solo recuentos, nunca tus notas ni el nombre de la pieza. Como máximo 200 piezas. **Olvidar mi historial** lo elimina. |
| Registros | `%LOCALAPPDATA%\Euterpes\Logs`, rotados hacia 1 MB, cuatro archivos. Registran errores, no tu música. |
| Soundfonts que descargaste, y copias de los que añadiste con *Guardar una copia* | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Tectonic, si dejas que Euterpes lo descargue | `%LOCALAPPDATA%\Euterpes\Tools` |
| Una copia del texto de la partitura | Dentro de cada archivo exportado (PDF, imágenes, MIDI, MusicXML o audio), para poder volver a abrirlo sin perder nada. Quien reciba el archivo también recibirá esa copia, incluidos los comentarios; puedes desactivarla en *Opciones ▸ General* ([detalles](import-export.md#una-copia-de-la-partitura-en-cada-archivo)). |

La ventana de error muestra la traza completa. **Copiar el informe** la copia al portapapeles con tu carpeta personal mostrada como `~`, para que no se comparta tu nombre de usuario.

## Seguridad de los archivos de partituras

Un archivo `.ly` puede contener código Scheme. El lector propio de Euterpes nunca lo ejecuta. LilyPond sí lo hace al dibujar, con tu mismo acceso al ordenador (LilyPond no tiene modo seguro desde la versión 2.23.12), así que Euterpes pregunta antes de dibujar una partitura que contenga `\include` o Scheme, y ejecuta LilyPond con un límite de tiempo en una carpeta temporal. Consulta [Grabado LilyPond](lilypond.md#seguridad).

## Eliminarlo todo

Quitado el programa, el desinstalador muestra una casilla sin marcar, **Delete the library, the settings, the logs and the caches** (el desinstalador está solo en inglés). Pulsa *OK* sin marcarla para quitar solo el programa; márcala antes y se eliminan también la biblioteca, la configuración, los registros y los datos locales. Una desinstalación silenciosa (`/VERYSILENT`) conserva los datos salvo que añadas `/DELETEDATA`. Para eliminar manualmente, borra la carpeta de la biblioteca, `%LOCALAPPDATA%\Euterpes` y la clave del Registro indicada arriba.
