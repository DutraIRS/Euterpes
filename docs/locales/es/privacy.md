# Privacidad

## ¿Qué deja tu computadora?

**Nada, aparte de una pequeña comprobación de actualización y las descargas que solicites.** Euterpes no tiene cuentas, ni telemetría ni anuncios, y no carga nada de Internet mientras trabajas. Estas son todas las solicitudes de red que puede realizar:

| Cuando | contactos Euterpes | Qué se envía |
|---|---|---|
| Aproximadamente 4 segundos después del inicio (se puede desactivar) | `https://dutrairs.github.io/Euterpes/version.json` | Una solicitud HTTPS para ese archivo, con el encabezado `User-Agent: Euterpes/<version>`. No envía partituras, preferencias ni identificadores. Los errores no generan avisos. |
| Haga clic en un enlace web, **Donar**, *Ayuda ▸ Documentación*, **Descargar** del aviso de actualización u **Obtener Audiveris** | Su navegador web abre la página | Nada de Euterpes. |
| Elige **Informe sobre GitHub…** en la ventana de error | Su navegador web abre un formulario de problema nuevo y vacío con un título | Nada hasta que pegue el informe y lo envíe usted mismo. |
| Durante la instalación, si eliges una fuente de sonido en la página Sonido del instalador | GitHub, o el espejo de MuseScore en OSU Open Source Lab para la mejor | Una descarga HTTPS de ese archivo. No se envía información sobre ti ni tu equipo. |
| Pulsas **Descargar** junto a una fuente gratuita en *Opciones ▸ Sonido* | Las mismas direcciones que usa el instalador | Una descarga HTTPS de ese archivo, con el encabezado `User-Agent: Euterpes/<version>`, que solo se conserva si su suma SHA-256 es correcta. No se envía información sobre ti ni tu equipo. |

Para detener la verificación de actualizaciones, desmarque *Ayuda ▸ Buscar actualizaciones al inicio* (o la misma casilla en Opciones). Luego, Euterpes no realiza ninguna solicitud de red propia.

LilyPond, Audiveris y la fuente de sonido se ejecutan o leen **en este equipo**. Tu trabajo nunca se sube.

## El micrófono

El micrófono se abre solo mientras escuchan el afinador, Práctica o Grabar. El sonido se analiza al llegar para detectar la altura y **nunca se envía** ni se escribe en los registros. Se almacena en un único caso: si marcas **Grabar esta ejecución** en Práctica y tocas con micrófono. La grabación permanece en `Documents\Euterpes\Recordings` hasta que la eliminas en *Grabaciones…* o manualmente. La grabación para notación mantiene las notas que tocaste solo en memoria, hasta que guardas la partitura.

Dos interruptores en la barra inferior anulan todo: el interruptor **micrófono** mantiene el micrófono cerrado cuando sea necesario, y el interruptor **sonido** silencia todo el programa. Son recordados.

## Dónde residen tus datos

| Qué | Dónde |
|---|---|
| Tus partituras | En la ubicación donde las guardes. |
| La biblioteca: LilyPond, MIDI, PDF, audio y `metadata.json` para cada pieza | La carpeta que elegiste, por defecto *Documentos\Euterpes\Library*. |
| Preferencias y progreso de la aventura | El registro, bajo `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| Qué practicar a continuación | `practice-progress.json` en `%LOCALAPPDATA%\Euterpes`. Sólo cuenta, nunca tus notas ni el nombre de la pieza. Como máximo 200 piezas. **Olvidar mi historial** lo elimina. |
| Registros | `%LOCALAPPDATA%\Euterpes\Logs`, rotado a aproximadamente 1 MB, cuatro archivos. Graban errores, no tu música. |
| Copias de fuentes de sonido que añadiste con *Conservar una copia* | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Una copia del texto de la partitura | Dentro de cada archivo exportado (PDF, imágenes, MIDI, MusicXML o audio), para poder volver a abrirlo sin perder nada. Quien reciba el archivo también recibirá esa copia, incluidos los comentarios; puedes desactivarla en *Opciones ▸ General* ([detalles](import-export.md#una-copia-de-la-partitura-en-cada-archivo)). |

La ventana de error muestra el seguimiento completo. **Copiar informe** lo coloca en el portapapeles y muestra tu carpeta personal como `~`, por lo que no comparte tu nombre de usuario.

## Seguridad de los archivos de partituras

Un archivo `.ly` puede contener código Scheme. El lector de Euterpes nunca lo ejecuta. LilyPond sí lo hace al grabar, con el mismo acceso que tú al equipo (LilyPond no ofrece un modo seguro desde la versión 2.23.12), por lo que Euterpes pide confirmación antes de grabar una partitura que contenga `\include` o Scheme y ejecuta LilyPond con un límite de tiempo en una carpeta temporal. Consulta [Grabado con LilyPond](lilypond.md#seguridad).

## Quitando todo

El desinstalador pregunta **¿Eliminar también la biblioteca y todos los datos de Euterpes?** Responde *No* (valor predeterminado) para quitar solo el programa. *Sí* elimina también la biblioteca, la configuración, los registros y los datos locales. Una desinstalación silenciosa (`/VERYSILENT`) conserva los datos salvo que añadas `/DELETEDATA`. Para eliminar manualmente, borra la carpeta de la biblioteca, `%LOCALAPPDATA%\Euterpes` y la clave del Registro indicada arriba.
