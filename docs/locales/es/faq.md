# Preguntas frecuentes

### ¿Euterpes es gratuito?

Sí. Es gratuito y de código abierto, publicado en el dominio público bajo [la Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Puedes apoyarlo con **Donar** (Ko-fi) en el programa o en el [sitio web](https://dutrairs.github.io/Euterpes/).

### ¿Está listo para el uso diario?

Sí. Euterpes es estable desde la 1.0 y sus pruebas son exhaustivas. La aplicación de Android sigue siendo una versión alfa. Guarda una copia de las partituras que te importen.

### ¿Funciona en Android?

Sí, como versión alfa, en tabletas y teléfonos: el mismo editor, la reproducción (también con un soundfont), la práctica, la grabación en notación, la importación y el escaneo de una página con la cámara, el afinador, el metrónomo y la biblioteca, adaptados al uso táctil. Escanear necesita los modelos de lectura, que llegan con la aplicación desde Google Play. El juego de ritmo y la lectura a primera vista también están en la aplicación, como pestañas de la página Práctica; el dictado solo está en el escritorio. Consulta [Euterpes en Android](android.md), que también explica cómo compilar la aplicación.

### ¿Necesita internet?

No. Todo funciona sin conexión. La única solicitud que hace por su cuenta es una pequeña comprobación de actualizaciones al iniciarse, que puedes desactivar. Consulta [Privacidad](privacy.md).

### ¿Es compatible con todos los archivos LilyPond?

No. Euterpes lee la parte común de LilyPond. Todo lo demás se mantiene en el texto, nunca se elimina y se muestra como un problema. Consulta [Texto de la partitura](score-text.md).

### ¿Necesito instalar LilyPond?

No. Euterpes dibuja, reproduce, exporta y edita partituras sin él. LilyPond es opcional, para PDF, PNG y SVG con calidad de impresión y una vista previa de impresión. Consulta [Grabado LilyPond](lilypond.md).

### ¿Por qué no se oye la reproducción?

Comprueba que Windows tenga un dispositivo de salida activo, que Euterpes no esté silenciado en el mezclador de volumen y que el interruptor del **altavoz** de la barra inferior no esté silenciado (**Ctrl+Mayús+K** lo alterna).

### La partitura no sigue lo que escribo

Se actualiza un momento después de que dejas de escribir. Si una línea está subrayada, hay un problema en el texto; pasa el ratón por encima para verlo.

### ¿Puedo importar un escaneo, un archivo MIDI o MusicXML?

Sí: *Archivo ▸ Importar…*, o suelta el archivo sobre la ventana. MusicXML, MEI, ABC, MIDI y LaTeX se leen directamente. Los escaneos y las imágenes (PDF, PNG, JPG, TIFF, SVG) se leen mediante [homr](https://github.com/liebharc/homr), que viene con Euterpes, y una grabación de una sola voz (WAV, MP3, FLAC, Ogg) se transcribe de oído. Ambas cosas son experimentales, así que revisa el resultado. En Android, Importar lee los mismos archivos, salvo que una página escaneada debe ser una imagen PNG o JPEG, y *Escanear* fotografía una con la cámara. Consulta [Importar y exportar](import-export.md).

### ¿Puedo tocar una pieza y obtener la partitura?

Sí, con un teclado MIDI, las teclas en pantalla o un micrófono: *Archivo ▸ Grabar desde el teclado o el micrófono…*, o **Grabar** en la cinta. En Android, **Grabar** está en la página Escribir (en el menú ⋮ en un teléfono). Consulta [Grabar en notación](recording.md).

### ¿Puedo practicar con un micrófono o un teclado MIDI?

Sí. En la página Práctica, elige un teclado MIDI o el micrófono en *Entrada* (una voz cada vez). Si las notas tocadas a tiempo cuentan como atrasadas, mide el retardo de entrada. Consulta [Practicar](practice.md).

### ¿Puedo usar mis propios sonidos de instrumentos?

Sí: *Opciones ▸ Sonido* descarga uno de los soundfonts gratuitos que enumera, o añade cualquier archivo SoundFont 2 (`.sf2`) que tengas, en el escritorio y en Android. Consulta [Tus propios soundfonts](soundfonts.md).

### ¿Se graba mi micrófono?

No, salvo que lo pidas. El micrófono solo se abre mientras escuchan el afinador, la práctica o la grabación. El sonido se analiza al llegar y nunca se envía. Solo se guarda en un caso: marcas **Grabar esta sesión** en la página Práctica y tocas con el micrófono; la grabación queda entonces en tu ordenador hasta que la borres. Consulta [Privacidad](privacy.md#el-micrófono).

### ¿Euterpes busca actualizaciones?

Sí, una vez al inicio: solicita un pequeño archivo al sitio web del proyecto, sin enviar datos sobre ti ni tus partituras. Si hay una versión más reciente, aparece un aviso una sola vez. Desactiva la comprobación en *Ayuda ▸ Buscar actualizaciones al iniciar*.

### ¿Cómo lo desinstalo y qué sucede con mis archivos?

Usa *Configuración ▸ Aplicaciones*. El desinstalador pregunta si deseas eliminar la biblioteca y todos los datos de Euterpes; de forma predeterminada los conserva. Las partituras guardadas en otros lugares siempre se conservan. Consulta [Primeros pasos](getting-started.md#desinstalar).

### ¿Qué idiomas habla?

La interfaz y la documentación están disponibles en árabe, alemán, español, francés, italiano, japonés, coreano, portugués brasileño, ruso y chino simplificado, además del inglés. La aplicación sigue el idioma del sistema y permite elegir otro en *Opciones*.

### ¿Puedo agrandar el programa o hacer que se quede quieto?

Sí, en el escritorio: *Opciones ▸ Accesibilidad* fija el **Tamaño del programa** (del 100 % al 200 %, a partir del siguiente inicio). **Movimiento tranquilo** detiene las palpitaciones, los estallidos y cualquier otro movimiento, y **Colores del resultado** puede dejar fuera de la práctica el rojo y el verde. Consulta [Opciones](options.md#accesibilidad).

### ¿Dónde puedo informar de un fallo?

*Ayuda ▸ Informar de un problema…* abre el formulario del [gestor de incidencias de GitHub](https://github.com/DutraIRS/Euterpes/issues), y *Ayuda ▸ Abrir la carpeta del registro* muestra el registro del programa, que se guarda solo en tu ordenador. Si aparece una ventana de error, **Informar en GitHub…** copia un informe para pegarlo en la incidencia. Incluye los pasos para reproducir y, cuando puedas compartirlo, una pequeña partitura.
