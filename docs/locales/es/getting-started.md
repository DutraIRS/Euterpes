# Primeros pasos

## Requisitos

- Windows 10 o posterior, de 64 bits, o un escritorio Linux de 64 bits: probado en Debian 13; Ubuntu 24.04 o posterior y otras distribuciones con glibc 2.39 o posterior deberían funcionar.
- Un dispositivo de salida de sonido.
- Opcional: un teclado MIDI o un micrófono, para [practicar](practice.md) y [grabar](recording.md).
- Opcional: [LilyPond](https://lilypond.org/) 2.24 o posterior, para grabado con calidad de impresión.

## Instalar

1. Descarga **Euterpes-Setup.exe** de la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest) y ejecútalo. O descomprime **Euterpes-Portable.zip** y ejecuta `Euterpes.exe`.
2. El instalador pregunta qué soundfont descargar, si quieres alguno, y dónde guardar la **biblioteca** de piezas (*Documentos\Euterpes\Library*, salvo que elijas otra carpeta); consulta [La biblioteca](library.md#elige-dónde-vive). Una instalación silenciosa admite `/LIBRARY=<folder>` y `/SOUNDFONT=light|standard|best|none`.
3. El instalador también puede crear un icono en el escritorio y asociar archivos `.ly` con Euterpes, de modo que al hacer doble clic se abren. Euterpes usa una sola ventana: un archivo abierto mientras se ejecuta va a esa ventana, que primero pide guardar tus cambios y pasa al frente.

Cada paquete está en la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest), cada uno con su suma de comprobación SHA-256 en `SHA256SUMS.txt`:

| Paquete | Para | Cómo |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 y 11, 64 bits | Ejecútalo. Pregunta por el soundfont y la biblioteca, como se indica arriba. |
| **Euterpes-Portable.zip** | Windows, sin instalar | Descomprímelo en cualquier lugar y ejecuta `Euterpes.exe`. La configuración y los registros van a `%LOCALAPPDATA%\Euterpes`, al igual que con el instalador, y pregunta dónde se guarda la biblioteca la primera vez. |
| **Microsoft Store** | Windows | Consíguelo en la Store; la Store lo mantiene actualizado. |
| **Euterpes-Linux-amd64.deb** | Debian y Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | Cualquier Linux de 64 bits | Descomprímelo en cualquier lugar y ejecuta `Euterpes/Euterpes`. |
| **Euterpes-Linux-x86_64.flatpak** | Cualquier Linux con Flatpak | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, luego `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | Cualquier Linux con snapd | `sudo snap install euterpes`, o desde [la Snap Store](https://snapcraft.io/euterpes); se mantiene al día. |

El sonido necesita PortAudio (`libportaudio2`), que instala el paquete `.deb`; para grabado con calidad de impresión, ejecuta `sudo apt install lilypond`. El Flatpak puede leer tu carpeta personal y usa los dispositivos de sonido; el snap pide lo mismo mediante sus conectores de interfaz (*plugs*).

Euterpes no necesita cuenta ni Internet.

## El primer inicio

**Deberías ver** la página Escribir con el *Epitafio de Seikilos* abierto: el texto LilyPond a la izquierda, el pentagrama a la derecha y la barra de reproducción en la parte inferior.

Puede que se te ofrezcan dos cosas, una sola vez:

- **Elige tu biblioteca.** Elige una carpeta para tu [biblioteca](library.md). La predeterminada es *Documentos\Euterpes\Library*. Allí se ponen diez piezas para probar. Después del instalador de Windows, que ya lo preguntó, este paso se omite y la biblioteca se llena de inmediato.
- **El viaje de Orfeo.** Una aventura breve que enseña el programa, una habilidad cada vez. Elige *Empezar la aventura* o *Ahora no*. Te espera en **Ayuda** cuando la quieras.

## La ventana

Una barra a la izquierda elige la página:

| Página | Atajo | Para |
|---|---|---|
| Escribir | Ctrl+1 | El texto y el pentagrama. |
| Práctica | Ctrl+2 | Tocar tu parte. |
| Afinador | Ctrl+3 | Afinar un instrumento. |
| Metrónomo | Ctrl+4 | Un clic con un péndulo oscilante. |
| Biblioteca | Ctrl+5 | Tus piezas. |

Debajo de la barra están **Donar** (Euterpes es gratis; Donar abre Ko-fi) y **Opciones** (Ctrl+,).

La barra inferior contiene Reproducir, Detener, el tempo, un botón para el metrónomo, los interruptores de micrófono y sonido, y un contador de problemas del texto.

## Abrir una partitura

Pulsa **Ctrl+O** y elige un archivo `.ly`. También puedes iniciar Euterpes con un archivo: `Euterpes.exe piece.ly`, o arrastrar un archivo desde el Explorador o un gestor de archivos hasta la ventana: un archivo `.ly` se abre, y cualquier otro (MusicXML, MIDI, una grabación, una página escaneada) se importa. Para traer otros tipos de archivo, consulta [Importar y exportar](import-export.md).

Pulsa **Ctrl+S** para guardar. Euterpes guarda exactamente el texto que ves. Si otro programa ha cambiado el archivo desde que Euterpes lo leyó, antes se te pregunta, y esa versión se conserva a su lado con otro nombre.

## Temas e idioma

*Ver ▸ Tema del programa* (u Opciones) ofrece Seguir Windows (en Linux, Seguir el sistema), Claro, Oscuro, Sepia, Medianoche, Negro y Alto contraste. Se recuerda la elección. *Opciones ▸ General ▸ Idioma* elige el idioma, que se usa a partir del siguiente inicio, y *Opciones ▸ Accesibilidad*, el tamaño de todo el programa, del 100 al 200 %. Opciones también tiene *Partir las líneas largas del editor en el borde de la ventana*: desactivada de forma predeterminada, así que un compás largo se queda en una sola línea del texto; márcala para ajustar el texto al ancho del panel.

## Actualizaciones

Aproximadamente cuatro segundos después de iniciarse, Euterpes realiza una solicitud HTTPS para `https://dutrairs.github.io/Euterpes/version.json`. Envía la versión del programa en el agente de usuario y nada más. Si existe una versión más reciente, un pequeño aviso dice en una frase qué hay de nuevo y ofrece **Descargar**; aparece una vez por versión. **Descargar** abre la Snap Store en un snap, el `.deb` más reciente en una instalación desde `.deb`, la Microsoft Store en Windows y, en los demás casos, las descargas del sitio web. En Windows, el aviso espera a que la Microsoft Store ofrezca la nueva versión, lo que puede tardar unos días tras su lanzamiento. Si falla, no se muestra nada.

Para desactivar la comprobación, desmarca *Ayuda ▸ Buscar actualizaciones al iniciar* o *Buscar actualizaciones al iniciar* en Opciones.

## Desinstalar

Usa *Configuración ▸ Aplicaciones* o el desinstalador de la carpeta de instalación. Muestra una casilla sin marcar, **Delete the library, the settings, the logs and the caches** (el texto de esa casilla está solo en inglés): pulsa *OK* sin marcarla y solo se quita el programa, para que puedas reinstalar sin perder nada. Consulta [Privacidad](privacy.md#dónde-residen-tus-datos) para saber qué se guarda y dónde.

## Ejecutar desde el código fuente

Los desarrolladores pueden ejecutar Euterpes desde un entorno Python 3.12; consulta [Desarrollo](development.md).
