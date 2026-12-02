# Empezando

## Requisitos

- Windows 10 o posterior, 64 bits o escritorio Linux de 64 bits: probado en Debian 13; Ubuntu 24.04 o posterior y otras distribuciones con glibc 2.39 o posterior deberían funcionar.
- Un dispositivo de salida de sonido.
- Opcional: un teclado MIDI o un micrófono, para [practicar](practice.md) y [grabar](recording.md).
- Opcional: [LilyPond](https://lilypond.org/) 2.24 o posterior, para grabado con calidad de impresión.

## Instalar

1. Descargue **Euterpes-Setup.exe** de la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest) y ejecútelo. O descomprima **Euterpes-Portable.zip** y ejecute `Euterpes.exe`.
2. El instalador pregunta qué fuente de sonido descargar y dónde guardar la **biblioteca** de piezas (*Documentos\Euterpes\Biblioteca*, salvo que elijas otra carpeta); consulta [La biblioteca](library.md#elige-dónde-vive). Una instalación silenciosa requiere `/LIBRARY=<folder>` y `/SOUNDFONT=light|standard|best|none`.
3. El instalador también puede crear un icono en el escritorio y asociar archivos `.ly` con Euterpes, de modo que al hacer doble clic se abren. Euterpes mantiene una ventana: un archivo abierto mientras se ejecuta va a esa ventana, que solicita guardar los cambios primero y pasa al frente.

Cada paquete está en la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest), cada uno con su suma de comprobación SHA-256 en `SHA256SUMS.txt`:

| Paquete | Para | Cómo |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 y 11, 64 bits | Ejecútalo. Pregunta por la fuente de sonido y la biblioteca, como se indica arriba. |
| **Euterpes-Portable.zip** | Windows, sin instalar | Descomprímelo en cualquier lugar y ejecuta `Euterpes.exe`. La configuración y los registros van a `%LOCALAPPDATA%\Euterpes`, al igual que con el instalador, y pregunta dónde se guarda la biblioteca la primera vez. |
| **Tienda Microsoft** | Windows | Consíguelo en la Tienda, una vez que aparezca allí; la Tienda lo mantiene actualizado. |
| **Euterpes-Linux-amd64.deb** | Debian y Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | Cualquier Linux de 64 bits | Descomprímelo en cualquier lugar y ejecuta `Euterpes/Euterpes`. |
| **Euterpes-Linux-x86_64.flatpak** | Cualquier Linux con Flatpak | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, luego `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | Cualquier Linux con snapd | `sudo snap install euterpes`, cuando se publique. |

El sonido necesita PortAudio (`libportaudio2`), que instala el paquete `.deb`; para grabado con calidad de impresión, ejecuta `sudo apt install lilypond`. El Flatpak puede leer tu carpeta personal y usar los dispositivos de sonido; el complemento solicita los permisos correspondientes mediante su interfaz.

Euterpes no necesita cuenta ni Internet.

## El primer comienzo

**Deberías ver** la página Escribir con la *Canción de Seikilos* abierta: el texto LilyPond a la izquierda, la partitura a la derecha y la barra de reproducción en la parte inferior.

Se pueden ofrecer dos cosas una vez:

- **Elija su biblioteca.** Elija una carpeta para su [biblioteca](library.md). El valor predeterminado es *Documentos\Euterpes\Biblioteca*. Allí se ponen diez piezas para probar. Después del instalador de Windows, que ya lo solicitó, esto se omite y la biblioteca se llena de inmediato.
- **El viaje de Orfeo.** Una aventura corta que enseña el programa, una habilidad a la vez. Elige *Comenzar la aventura* o *Ahora no*. Espera en **Ayuda** cuando lo desees.

## La ventana

Un carril a la izquierda elige la página:

| Página | Atajo | Para |
|---|---|---|
| Escribir | Ctrl+1 | El texto y el pentagrama. |
| Práctica | Ctrl+2 | Haciendo tu parte. |
| Afinador | Ctrl+3 | Afinar un instrumento. |
| Metrónomo | Ctrl+4 | Un clic con un péndulo oscilante. |
| Biblioteca | Ctrl+5 | Tus piezas. |

Debajo del riel están **Donar** (Euterpes es gratis; Donar abre Ko-fi) y **Opciones** (Ctrl+).

La barra inferior contiene Reproducir, Detener, el tempo, un botón para el metrónomo, los interruptores de micrófono y sonido, y un contador de problemas del texto.

## Abrir una partitura

Presione **Ctrl+O** y elija un archivo `.ly`. También puedes iniciar Euterpes con un archivo: `Euterpes.exe piece.ly`. Para importar otros tipos de archivos, consulte [Importar y exportar](import-export.md).

Presione **Ctrl+S** para guardar. Euterpes guarda exactamente el texto que ves.

## Temas e idioma

*Ver ▸ Tema* (u Opciones) ofrece Seguir Windows (en Linux, Seguir el sistema), Claro, Oscuro, Sepia, Medianoche y Alto contraste. Se recuerda la elección. Las opciones también tienen *Romper líneas largas en el editor en el borde de la ventana*: desactivada de forma predeterminada, por lo que una barra larga permanece en una línea del texto; márquelo para ajustar el texto al ancho del panel.

## Actualizaciones

Aproximadamente cuatro segundos después de iniciarse, Euterpes realiza una solicitud HTTPS para `https://dutrairs.github.io/Euterpes/version.json`. Envía la versión del programa en el agente de usuario y nada más. Si existe una versión más reciente, un pequeño aviso ofrece **Descargar** (abre la página de lanzamientos); aparece una vez por versión. Los fracasos guardan silencio.

Para detener la verificación, desmarque *Ayuda ▸ Buscar actualizaciones al inicio* o *Buscar actualizaciones al inicio* en Opciones.

## Desinstalar

Usa *Configuración ▸ Aplicaciones* o el desinstalador de la carpeta de instalación. Pregunta si deseas eliminar **la biblioteca y todos los datos de Euterpes** (configuración, registros, cachés y copias de fuentes de sonido). De forma predeterminada conserva todo, para que puedas reinstalar sin perderlo. Consulta [Privacidad](privacy.md#donde-residen-tus-datos) para saber qué se guarda y dónde.

## Ejecutar desde la fuente

Los desarrolladores pueden ejecutar Euterpes desde un entorno Python 3.12; consulte [Desarrollo](development.md).
