# Privacidad

## ¿Qué deja tu computadora?

**Nada, aparte de una pequeña comprobación de actualización y las descargas que solicites.** Euterpes no tiene cuentas, ni telemetría ni anuncios, y no carga nada de Internet mientras trabajas. Estas son todas las solicitudes de red que puede realizar:

| Cuando | contactos Euterpes | Qué se envía |
|---|---|---|
| Aproximadamente 4 segundos después de que comienza (se puede apagar) | `https://dutrairs.github.io/Euterpes/version.json` | Una solicitud HTTPS para ese archivo, con el encabezado `User-Agent: Euterpes/<version>`. Sin puntuaciones, configuraciones o identificadores. Los fracasos guardan silencio. |
| Haga clic en un enlace web, **Donar**, *Ayuda ▸ Documentación*, **Descargar** del aviso de actualización u **Obtener Audiveris** | Su navegador web abre la página | Nada de Euterpes. |
| Elige **Informe sobre GitHub…** en la ventana de error | Su navegador web abre un formulario de problema nuevo y vacío con un título | Nada hasta que pegue el informe y lo envíe usted mismo. |
| Durante la instalación, si elige un soundfont en la página Sonido del instalador | GitHub, o el espejo MuseScore en OSU Open Source Lab para obtener el mejor | Una descarga HTTPS de ese archivo. Nada sobre usted o su computadora. |
| Presionas **Descargar** junto a un soundfont gratuito en *Opciones ▸ Sonido* | Las mismas direcciones que las del instalador | Una descarga HTTPS de ese archivo, con el encabezado `User-Agent: Euterpes/<version>`, se conserva solo si su suma de comprobación SHA-256 es correcta. Nada sobre usted o su computadora. |

Para detener la verificación de actualizaciones, desmarque *Ayuda ▸ Buscar actualizaciones al inicio* (o la misma casilla en Opciones). Luego, Euterpes no realiza ninguna solicitud de red propia.

LilyPond, Audiveris y su soundfont se ejecutan o se leen **en esta computadora**. Su trabajo nunca se sube.

## El micrófono

El micrófono se abre sólo mientras se escucha el afinador, la práctica o la grabación. El sonido se analiza a medida que llega para encontrar el tono y **nunca se envía** ni se escribe en los registros. Se almacena en un solo caso: marca **Grabar esta ejecución** en la página de Práctica y juega con el micrófono. La grabación luego permanece en `Documents\Euterpes\Recordings` hasta que la delete, en *Grabaciones...* o manualmente. La grabación en notación mantiene las notas que tocó solo en la memoria, hasta que guarde la partitura.

Dos interruptores en la barra inferior anulan todo: el interruptor **micrófono** mantiene el micrófono cerrado cuando sea necesario, y el interruptor **sonido** silencia todo el programa. Son recordados.

## Dónde residen tus datos

| Qué | Dónde |
|---|---|
| Tus puntuaciones | Dondequiera que los guardes. |
| La biblioteca: LilyPond, MIDI, PDF, audio y `metadata.json` para cada pieza | La carpeta que elegiste, por defecto *Documentos\Euterpes\Library*. |
| Preferencias y progreso de la aventura | El registro, bajo `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| Qué practicar a continuación | `practice-progress.json` en `%LOCALAPPDATA%\Euterpes`. Sólo cuenta, nunca tus notas ni el nombre de la pieza. Como máximo 200 piezas. **Olvidar mi historial** lo elimina. |
| Registros | `%LOCALAPPDATA%\Euterpes\Logs`, rotado a aproximadamente 1 MB, cuatro archivos. Graban errores, no tu música. |
| Copias de soundfonts que agregaste con *Conservar una copia* | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Una copia del texto de la partitura | Dentro de cada archivo que exportas (PDF, imágenes, MIDI, MusicXML, audio), se abre nuevamente sin perder nada. A quien le envíes el archivo también lo recibirá, incluidos los comentarios; desactívelo en *Opciones ▸ General* ([detalles](import-export.md#a-copy-of-the-score-in-every-file)). |

La ventana de error muestra el rastreo completo. **Copiar el informe** lo escribe en el portapapeles con su carpeta home mostrada como `~`, por lo que su nombre de usuario no se comparte.

## Seguridad de los archivos de partituras

Un archivo `.ly` puede contener código de esquema. El propio lector Euterpes nunca lo ejecuta. LilyPond lo hace, cuando graba, con su acceso a la computadora (LilyPond no ha tenido modo seguro desde la versión 2.23.12), por lo que Euterpes pregunta antes de grabar una partitura que contenga `\include` o Scheme, y ejecuta LilyPond con un límite de tiempo en una carpeta temporal. Consulte [Grabado LilyPond](lilypond.md#safety).

## Quitando todo

El desinstalador pregunta **¿También delete su biblioteca Euterpes y todos los datos de Euterpes?** Diga *No* (el valor predeterminado) y solo se ejecutará el programa. Diga *Sí* y la carpeta de la biblioteca, la configuración, los registros y los datos locales también se eliminarán. Una desinstalación silenciosa (`/VERYSILENT`) conserva sus datos a menos que agregue `/DELETEDATA`. Para delete manualmente, elimine la carpeta de la biblioteca, `%LOCALAPPDATA%\Euterpes` y la clave de registro anterior.
