# Preguntas frecuentes

### ¿Es gratuito Euterpes?

Sí. Es gratuito y de código abierto, publicado en el dominio público bajo [la Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Puedes apoyarlo con **Donate** (Ko-fi) en el programa o en el [sitio web](https://dutrairs.github.io/Euterpes/).

### ¿Está listo para el uso diario?

Es software pre-alfa. Funciona y sus pruebas son exhaustivas, pero aún no hay versión estable. Conserva una copia de las partituras que te importen.

### ¿Necesita internet?

No. Todo funciona sin conexión. Su única petición propia es una pequeña comprobación de actualizaciones al arrancar, que puedes desactivar. Mira [Privacidad](privacy.md).

### ¿Admite cualquier archivo LilyPond?

No. Euterpes lee la parte común de LilyPond. Todo lo demás se conserva en el texto, nunca se borra, y se muestra como problema. Mira [Texto de la partitura](score-text.md).

### ¿Necesito LilyPond instalado?

No. Euterpes dibuja, reproduce, exporta y edita partituras sin él. LilyPond es opcional, para PDF, PNG y SVG de calidad de imprenta y una vista previa de impresión. Mira [Grabado con LilyPond](lilypond.md).

### ¿Por qué no suena nada?

Comprueba que Windows tiene un dispositivo de salida activo, que Euterpes no está silenciado en el mezclador de volumen y que el interruptor de **sonido** de la barra inferior no está en silencio (**Ctrl+Mayús+M** lo alterna).

### La partitura no sigue lo que escribo

Sigue al texto un instante después de que dejes de escribir. Si una línea está subrayada, hay un problema en el texto; deja el ratón encima.

### ¿Puedo importar un escaneo, un archivo MIDI o MusicXML?

Sí: *File ▸ Import…*. MusicXML, MIDI y LaTeX se leen directamente. Los escaneos (PDF, PNG, JPG, TIFF) necesitan el programa gratuito [Audiveris](https://audiveris.github.io/audiveris/), que Euterpes no instala. Mira [Importar y exportar](import-export.md).

### ¿Puedo tocar una pieza y obtener la partitura?

Sí, con un teclado MIDI, las teclas en pantalla o un micrófono: *File ▸ Record from keyboard or microphone…*. Mira [Grabar en notación](recording.md).

### ¿Puedo practicar con micrófono o teclado MIDI?

Sí. En la página Practice elige en *You play on* un teclado MIDI o el micrófono (una voz a la vez). Si las notas tocadas a tiempo cuentan como tarde, mide el retardo de entrada. Mira [Practicar](practice.md).

### ¿Puedo usar mis propios sonidos de instrumento?

Sí: *Options ▸ Sound* añade un archivo SoundFont 2 (`.sf2`). Mira [Reproducción y metrónomo](playback.md).

### ¿Se graba mi micrófono?

No. El micrófono se abre solo mientras escuchan el afinador, la práctica o la grabación. El sonido se analiza al llegar y nunca se guarda ni se envía. Mira [Privacidad](privacy.md).

### ¿Busca Euterpes actualizaciones?

Sí, una vez al arrancar: una petición de un archivo pequeño del sitio web del proyecto, sin nada sobre ti ni tus partituras. Una versión nueva produce un aviso, una vez. Desactívalo con *Help ▸ Check for updates at startup*.

### ¿Cómo lo desinstalo y qué pasa con mis archivos?

Usa *Configuración ▸ Aplicaciones*. El desinstalador pregunta si borrar tu biblioteca y todos los datos de Euterpes; por defecto se conservan. Las partituras guardadas en otro sitio siempre se conservan. Mira [Primeros pasos](getting-started.md).

### ¿Qué idiomas habla?

La interfaz del programa está por ahora en inglés. Esta documentación también está en árabe, alemán, español, francés, italiano, japonés, coreano, portugués de Brasil, ruso y chino simplificado (algunas páginas recurren al inglés).

### ¿Dónde informo de un fallo?

En el [gestor de incidencias de GitHub](https://github.com/DutraIRS/Euterpes/issues). Si aparece una ventana de error, **Report on GitHub…** copia un informe para pegarlo en la incidencia. Incluye los pasos para reproducirlo y, si puedes, una partitura pequeña.
