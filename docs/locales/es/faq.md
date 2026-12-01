# Preguntas frecuentes

### ¿Euterpes es gratuito?

Sí. Es gratuito y de código abierto, publicado bajo [The Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Puedes apoyarlo con **Donar** (Ko-fi) en el programa o en el [sitio web](https://dutrairs.github.io/Euterpes/).

### ¿Está listo para el uso diario?

Es un software prealfa. Funciona y tiene una suite de pruebas, pero aún no existe una versión estable. Guarda una copia de las partituras que te importen.

### ¿Necesita Internet?

No. Todo funciona sin conexión. La única solicitud que realiza es una pequeña verificación de actualización al inicio, que puede desactivar. Consulte [Privacidad](privacy.md).

### ¿Es compatible con todos los archivos LilyPond?

No. Euterpes lee la parte común de LilyPond. Todo lo demás se mantiene en el texto, nunca se elimina y se muestra como un problema. Consulta [Texto de la partitura](score-text.md).

### ¿Necesito instalar LilyPond?

No. Euterpes dibuja, reproduce, exporta y edita partituras sin él. LilyPond es opcional, para PDF, PNG y SVG con calidad de impresión y una vista previa de impresión. Consulte [Grabado LilyPond](lilypond.md).

### ¿Por qué la reproducción está en silencio?

Verifique que Windows tenga un dispositivo de salida activo, que Euterpes no esté silenciado en el mezclador de volumen y que el interruptor **altavoz** en la barra inferior no esté silenciado (**Ctrl+Shift+K** lo alterna).

### La partitura no sigue lo que escribo

Se actualiza un momento después de que dejas de escribir. Si una línea está subrayada, hay un problema en el texto; pasa el ratón por encima para verlo.

### ¿Puedo importar un escaneo, un archivo MIDI o MusicXML?

Sí: *Archivo ▸ Importar…*. MusicXML, MIDI y LaTeX se leen directamente. Los escaneos (PDF, PNG, JPG, TIFF) se leen mediante [Audiveris](https://audiveris.github.io/audiveris/), que viene con Euterpes; Esto es experimental, así que verifique el resultado con la página. Consulte [Importar y exportar](import-export.md).

### ¿Puedo tocar una pieza y obtener la partitura?

Sí, con un teclado MIDI, las teclas en pantalla o un micrófono: *Archivo ▸ Grabar desde teclado o micrófono…*. Consulte [Grabar en notación](recording.md).

### ¿Puedo practicar con un micrófono o un teclado MIDI?

Sí. En la página Práctica, elige un teclado MIDI o el micrófono en *Tocas con* (una voz a la vez). Si las notas tocadas a tiempo cuentan como tardías, mide el retardo de entrada. Consulta [Practicar](practice.md).

### ¿Puedo usar mis propios sonidos de instrumentos?

Sí: *Opciones ▸ Sonido* permite añadir un archivo SoundFont 2 (`.sf2`). Consulta [Reproducción y metrónomo](playback.md#tu-propia-fuente-de-sonido).

### ¿Mi micrófono está grabado?

No. El micrófono solo se abre mientras escuchan el afinador, Práctica o Grabar. El sonido se analiza al llegar y nunca se almacena ni se envía. Consulta [Privacidad](privacy.md#el-micrófono).

### ¿Euterpes busca actualizaciones?

Sí, una vez al inicio: solicita un pequeño archivo al sitio web del proyecto, sin enviar datos sobre ti ni tus partituras. Si hay una versión más reciente, aparece un aviso una sola vez. Desactiva la opción en *Ayuda ▸ Buscar actualizaciones al inicio*.

### ¿Cómo lo desinstalo y qué sucede con mis archivos?

Usa *Configuración ▸ Aplicaciones*. El desinstalador pregunta si deseas eliminar la biblioteca y todos los datos de Euterpes; de forma predeterminada los conserva. Las partituras guardadas en otros lugares siempre se conservan. Consulta [Primeros pasos](getting-started.md#desinstalar).

### ¿Qué idiomas habla?

La interfaz y la documentación están disponibles en árabe, alemán, español, francés, italiano, japonés, coreano, portugués brasileño, ruso y chino simplificado, además del inglés. La aplicación sigue el idioma del sistema y permite elegir otro en *Opciones*.

### ¿Dónde puedo informar un defecto?

*Ayuda ▸ Informar un problema…* abre el formulario en el [rastreador de problemas GitHub](https://github.com/DutraIRS/Euterpes/issues), y *Ayuda ▸ Abrir la carpeta de registro* muestra el registro del programa, que se guarda únicamente en su computadora. Si aparece una ventana de error, **Informe sobre GitHub…** copia un informe para pegarlo en el problema. Incluye los pasos para reproducir y, cuando puedas compartirlo, una pequeña partitura.
