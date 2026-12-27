# Arquitectura

Euterpes tiene cinco capas y una prueba (`tests/test_architecture.py`) falla la compilación cuando una importación infringe una regla.

```text
ui/         Widgets Qt. El único paquete que importa widgets de PySide6.
services/   Casos de uso sin Qt: documento abierto, reproducción, práctica, grabación e importación.
adapters/   Hardware y programas externos: tarjeta de sonido, puertos MIDI, LilyPond, homr, MP3 y Ogg.
dsp/        Procesamiento de señal con numpy: voces del sintetizador, soundfonts, clics y detección de altura.
core/       El dominio en Python puro, solo biblioteca estándar: subconjunto de LilyPond,
            modelo de partitura, temporización, disposición del grabado, lógica de práctica y puertos.
```

- `core` importa solo la biblioteca estándar.
- `dsp` importa numpy y `core`.
- `adapters` importa su biblioteca de terceros, `core` y `dsp`; nunca Qt.
- `services` importa solo `core`. Reciben adaptadores como argumentos del constructor.
- `ui` puede importar todo. Nada importa `ui` excepto `app.py`, la raíz de composición, `__main__.py`, y `cli.py` con `cli_tools.py`, que pintan imágenes fuera de pantalla con el pintor del motor de grabado.
- `mobile.py`, la fachada de la aplicación de Android, y sus partes `mobile_*.py` importan `core`, `dsp`, `services`, `paths` e `i18n`, `omr_worker` con homr para el escaneo con la cámara, y latex2mathml para los bloques LaTeX; nunca Qt ni `ui`.

Cada dependencia externa (el reloj, la tarjeta de sonido, el puerto MIDI, el sintetizador, el motor de grabado para impresión, los motores de reconocimiento, el codificador MP3) es un pequeño `Protocol` en `core/ports.py`, con un doble falso (*fake*) en las pruebas. Esto es lo que permite probar todo el programa sin hardware.

Tres reglas dan forma al código:

1. **El texto es la verdad.** Una partitura es un archivo `.ly`. Las ediciones del pentagrama son funciones puras que devuelven cambios de texto (`core/lilypond/note_edits.py`, `editing.py`); el modelo de la partitura nunca se modifica para volver a escribirlo.
2. **Tiempo exacto.** Las posiciones y duraciones escritas son `Fraction` de una redonda. Solo se convierten en segundos de coma flotante en el borde.
3. **Puertos, no hardware.** Un puerto se añade junto con su primer usuario.

Las decisiones que lo sustentan están en los [registros de decisiones](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): la pila (ADR 1), las capas (ADR 2), el texto como única fuente de verdad (ADR 3), los dos motores de grabado (ADR 4), el reloj único (ADR 5), el formato de partitura que sigue siendo LilyPond (ADR 6), Android con Chaquopy (ADR 7), la reproducción renderizada de antemano (ADR 8), leer y editar (ADR 9), añadir al texto de la partitura (ADR 10) y un solo núcleo para todas las plataformas (ADR 11).

## Los módulos principales

| Módulo | Función |
|---|---|
| `core/pitch.py`, `duration.py` | Alturas con su grafía, tonalidades, intervalos; duraciones como fracciones exactas |
| `core/model.py` | El modelo de partitura: eventos, voces, pentagramas, compases, repeticiones |
| `core/lilypond/` | Analizador léxico, analizador sintáctico, intérprete, escritor, ediciones de texto, documento |
| `core/editing/` | Las herramientas del pentagrama como datos simples, compartidas por el escritorio y Android: herramientas armadas, selecciones, colocaciones, acciones de compás |
| `core/bars.py`, `timing.py` | Dividir el tiempo en compases; mapa de tempo, orden de reproducción |
| `core/playback.py` | De la partitura a notas sonoras con su tiempo |
| `core/metronome.py`, `transport.py`, `looping.py` | Clics y cuenta previa; reproducir, buscar, tempo; bucle y rampa de tempo |
| `core/engraving/`, `engraved.py` | La disposición del motor de grabado en vivo; el resultado grabado de LilyPond |
| `core/practice/` | Notas esperadas, seguidores, evaluación, calibración, estadísticas de puntos débiles, sugerencias |
| `core/exercises/` | La música de los ejercicios (planes de frase, ritmos, melodías) y la corrección del dictado |
| `core/recording.py`, `transcription.py` | Notas tocadas en vivo convertidas en partitura; la única voz que se oye en una grabación, puesta por escrito |
| `core/importers/`, `core/exporters/` | Entrada de MusicXML, MEI, ABC, MIDI y LaTeX, con los arreglos que necesita una página escaneada; salida de MusicXML |
| `core/carrier.py` | La copia de la partitura dentro de cada archivo exportado |
| `core/latex_page.py` | Un bloque LaTeX como página web con MathML, para un teléfono sin TeX |
| `core/instruments.py`, `tuning.py` | Registros de los instrumentos; cálculos y cuerdas del afinador |
| `core/library.py` | Metadatos de piezas de la biblioteca |
| `core/midifile.py` | Un escritor mínimo de archivos MIDI estándar |

## Las otras capas

| Capa | Ejemplos |
|---|---|
| `dsp/` | `synth.py` (voces internas), `sf2.py` y `soundfont.py` (archivos SoundFont 2), `switching.py`, `offline.py` (generación de muestras), `flac.py` (exportación FLAC, solo con numpy), `pitch.py` (YIN), `click.py`, `woodblock.py` (el sonido del juego de ritmo) |
| `adapters/` | `audio.py` (tarjeta de sonido), `midi.py`, `lilypond.py`, `omr.py` (homr, que ejecuta `omr_worker.py` en un proceso propio; los módulos `omr_*.py` junto al proceso en `euterpes/`, unos ochenta, leen o corrigen cada uno una cosa de una página, como sus palabras, sus horquillas o su pedal), `mp3.py` (LAME), `ogg.py` (Ogg Vorbis, mediante soundfile), `sound_files.py` (grabaciones, mediante miniaudio), `updates.py`, `downloads.py` (soundfonts y Tectonic, comprobados por SHA-256) |
| `services/` | `session.py`, `player.py`, `render_playback.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (conexión principal; `window_parts.py` construye sus partes, los archivos `*_controller.py` mantienen sus funciones), páginas, `exercises.py` (las pestañas de los ejercicios), `staff_editor.py` (de gestos en el pentagrama a ediciones de texto), `score_view.py`, `theme.py`, `tutorial.py` |

El estado mutable vive en unos pocos servicios; el modelo en `core` está congelado (clases de datos `slots`).
