# Preguntas frecuentes

### ¿Euterpes es gratuito?

Sí. Es gratuito y de código abierto, liberado al dominio público bajo [la cancelación de licencia] (https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Puedes apoyarlo con **Donar** (Ko-fi) en el programa o en el [sitio web](https://dutrairs.github.io/Euterpes/).

### ¿Está listo para el uso diario?

Es un software pre-alfa. Funciona y sus pruebas son exhaustivas, pero aún no existe una versión estable. Guarde una copia de las puntuaciones que le interesen.

### ¿Necesita Internet?

No. Todo funciona sin conexión. La única solicitud que realiza es una pequeña verificación de actualización al inicio, que puede desactivar. Consulte [Privacidad](privacy.md).

### ¿Es compatible con todos los archivos LilyPond?

No. Euterpes lee la parte común de LilyPond. Todo lo demás se mantiene en el texto, nunca se elimina y se muestra como un problema. Consulte [Texto de la partitura] (score-text.md).

### ¿Necesito instalar LilyPond?

No. Euterpes dibuja, reproduce, exporta y edita partituras sin él. LilyPond es opcional, para PDF, PNG y SVG con calidad de impresión y una vista previa de impresión. Consulte [Grabado LilyPond](lilypond.md).

### ¿Por qué la reproducción está en silencio?

Verifique que Windows tenga un dispositivo de salida activo, que Euterpes no esté silenciado en el mezclador de volumen y que el interruptor **altavoz** en la barra inferior no esté silenciado (**Ctrl+Shift+K** lo alterna).

### La puntuación no sigue mi escritura

Sigue un momento después de que dejas de escribir. Si una línea está subrayada, hay un problema en el texto; Apoye el ratón sobre él.

### ¿Puedo importar un escaneo, un archivo MIDI o MusicXML?

Sí: *Archivo ▸ Importar…*. MusicXML, MIDI y LaTeX se leen directamente. Los escaneos (PDF, PNG, JPG, TIFF) se leen mediante [Audiveris](https://audiveris.github.io/audiveris/), que viene con Euterpes; Esto es experimental, así que verifique el resultado con la página. Consulte [Importar y exportar](import-export.md).

### ¿Puedo tocar una pieza y obtener la partitura?

Sí, con un teclado MIDI, las teclas en pantalla o un micrófono: *Archivo ▸ Grabar desde teclado o micrófono…*. Consulte [Grabar en notación](recording.md).

### ¿Puedo practicar con un micrófono o un teclado MIDI?

Sí. En la página Práctica, elige *Tocas en* un teclado MIDI o el micrófono (una voz a la vez). Si las notas que toca a tiempo cuentan como retrasadas, mida el retraso de entrada. Ver [Practicando](practice.md).

### ¿Puedo usar mis propios sonidos de instrumentos?

Sí: *Opciones ▸ Sonido* agrega un archivo SoundFont 2 (`.sf2`). Consulte [Reproducción y metrónomo](playback.md#your-own-soundfont).

### ¿Mi micrófono está grabado?

No. El micrófono se abre sólo mientras el afinador, la práctica o la grabación escuchan. El sonido se analiza tal como llega y nunca se almacena ni se envía. Consulte [Privacidad](privacy.md#the-microphone).

### ¿Euterpes busca actualizaciones?

Sí, una vez al inicio: una solicitud de un pequeño archivo en el sitio web del proyecto, sin nada sobre ti ni tus puntuaciones. Una versión más nueva genera un aviso una vez. Desactive la marca con *Ayuda ▸ Buscar actualizaciones al inicio*.

### ¿Cómo lo desinstalo y qué sucede con mis archivos?

Utilice *Configuración ▸ Aplicaciones*. El desinstalador pregunta si desea delete su biblioteca y todos los datos de Euterpes; el valor predeterminado es conservarlos. Las puntuaciones que hayas guardado en otro lugar siempre se conservan. Consulte [Primeros pasos] (getting-started.md#uninstalling).

### ¿Qué idiomas habla?

La interfaz del programa está en inglés y portugués brasileño; sigue el idioma de su sistema y *Opciones* elige otro. Esta documentación también está disponible en árabe, alemán, español, francés, italiano, japonés, coreano, portugués brasileño, ruso y chino simplificado (algunas páginas vuelven al inglés).

### ¿Dónde puedo informar un defecto?

*Ayuda ▸ Informar un problema…* abre el formulario en el [rastreador de problemas GitHub](https://github.com/DutraIRS/Euterpes/issues), y *Ayuda ▸ Abrir la carpeta de registro* muestra el registro del programa, que se guarda únicamente en su computadora. Si aparece una ventana de error, **Informe sobre GitHub…** copia un informe para pegarlo en el problema. Incluye los pasos para reproducir y, cuando puedas compartirlo, una pequeña partitura.
