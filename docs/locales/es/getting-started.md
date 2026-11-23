# Primeros pasos

## Requisitos

- Windows 10 o posterior, de 64 bits, o un escritorio Linux de 64 bits: probado en Debian 13; Ubuntu 24.04 o posterior y otras distribuciones con glibc 2.39 o posterior deberían funcionar.
- Un dispositivo de salida de sonido.
- Opcional: un teclado MIDI o un micrófono, para [practicar](practice.md) y [grabar](recording.md).
- Opcional: [LilyPond](https://lilypond.org/) 2.24 o posterior, para un grabado de calidad de imprenta.
- Opcional: [Audiveris](https://audiveris.github.io/audiveris/), para leer partituras escaneadas.

## Instalar

1. Descarga **Euterpes-Setup.exe** de la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest) y ejecútalo. O descomprime **Euterpes-Portable.zip** y ejecuta `Euterpes.exe`.
2. El instalador también puede crear un icono de escritorio y asociar los archivos `.ly` con Euterpes, para abrirlos con doble clic.

En Linux, instala **Euterpes-Linux-amd64.deb** en Debian o Ubuntu (`sudo apt install ./Euterpes-Linux-amd64.deb`), o descomprime **Euterpes-Linux-x86_64.tar.gz** donde quieras y ejecuta `Euterpes/Euterpes`. El sonido necesita PortAudio (`libportaudio2`), que el .deb instala; para un grabado de calidad de impresión, `sudo apt install lilypond`.

Euterpes no necesita cuenta ni internet.

## El primer arranque

**Deberías ver** la página Write con la *Song of Seikilos* abierta: el texto LilyPond a la izquierda, el pentagrama a la derecha y la barra de reproducción abajo.

Una sola vez se pueden ofrecer dos cosas:

- **Choose your library.** Elige una carpeta para tu [biblioteca](library.md). Por defecto es *Documents\Euterpes\Library*. Allí se ponen siete piezas para probar.
- **Orpheus' Journey.** Una breve aventura que enseña el programa, habilidad a habilidad. Elige *Begin the adventure* o *Not now*. Queda en el menú **Help** cuando quieras.

## La ventana

Una barra a la izquierda elige la página:

| Página | Atajo | Para |
|---|---|---|
| Write | Ctrl+1 | El texto y el pentagrama. |
| Practice | Ctrl+2 | Tocar tu parte. |
| Tuner | Ctrl+3 | Afinar un instrumento. |
| Metronome | Ctrl+4 | Un clic con péndulo oscilante. |
| Composition | Ctrl+5 | Añadir pentagramas de instrumentos. |
| Library | Ctrl+6 | Tus piezas. |

Debajo están **Donate** (Euterpes es gratuito; Donate abre Ko-fi) y **Options** (Ctrl+,).

La barra inferior tiene Play, Stop, el tempo, un botón al metrónomo, los interruptores de micrófono y sonido, y un contador de problemas del texto.

## Abrir una partitura

Pulsa **Ctrl+O** y elige un archivo `.ly`. También puedes iniciar Euterpes con un archivo: `Euterpes.exe piece.ly`. Para otros tipos de archivo, mira [Importar y exportar](import-export.md).

Pulsa **Ctrl+S** para guardar. Euterpes guarda exactamente el texto que ves.

## Temas

*View ▸ Theme* (u Options) ofrece Follow Windows (en Linux, Follow the system), Light, Dark, Sepia, Midnight y High contrast. Se recuerda tu elección.

## Actualizaciones

Unos cuatro segundos después de arrancar, Euterpes hace una única petición HTTPS a `https://dutrairs.github.io/Euterpes/version.json`. Envía la versión del programa en el agente de usuario y nada más. Si hay una versión nueva, un aviso pequeño ofrece **Download** (abre la página de versiones); aparece una vez por versión. Los fallos son silenciosos.

Para desactivarlo, desmarca *Help ▸ Check for updates at startup* o *Check for updates at startup* en Options.

## Desinstalar

Usa *Configuración ▸ Aplicaciones* o el desinstalador de la carpeta de instalación. Pregunta si quieres borrar **tu biblioteca y todos los datos de Euterpes** (ajustes, registros, cachés, copias de soundfonts). Por defecto se conserva todo, para poder reinstalar sin perder nada. Consulta [Privacidad](privacy.md) para saber qué hay dónde.

## Ejecutar desde el código fuente

Los desarrolladores pueden ejecutar Euterpes desde un entorno de Python 3.12; mira [Desarrollo](development.md).
