# Arquitectura

Euterpes tiene cinco capas y una prueba (`tests/test_architecture.py`) falla la compilación cuando una importación infringe una regla.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, recording, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, Audiveris, MP3.
dsp/        Signal processing with numpy: synthesiser voices, soundfonts, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` importa sólo la biblioteca estándar.
- `dsp` importa numpy y `core`.
- `adapters` importa su biblioteca de terceros, `core` y `dsp`; nunca Qt.
- `services` importa solo `core`. Reciben adaptadores como argumentos del constructor.
- `ui` puede importar todo. Nada importa `ui` excepto `app.py`, la raíz de la composición, y `cli.py`, que pinta imágenes fuera de la pantalla con el pintor del grabador.

Cada dependencia externa (el reloj, la tarjeta de sonido, el puerto MIDI, el sintetizador, el grabador de impresión, los motores de reconocimiento, el codificador MP3) es un pequeño `Protocol` en `core/ports.py`, con una falsificación en las pruebas. Esto es lo que permite probar todo el programa sin hardware.

Tres reglas dan forma al código:

1. **El texto es la verdad.** Una partitura es un archivo `.ly`. Las ediciones realizadas en el pentagrama son funciones puras que devuelven ediciones de texto (`core/lilypond/note_edits.py`, `editing.py`); el modelo de puntuación nunca se cambia ni se vuelve a escribir.
2. **Tiempo exacto.** Las posiciones y duraciones escritas son `Fraction` de una nota completa. Se convierten en segundos flotantes sólo en el borde.
3. **Puertos, no hardware.** Un puerto se agrega junto con su primer usuario.

Las decisiones detrás de esto son los [registros de decisión] (https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): la pila (ADR 1), las capas (ADR 2), el texto como única fuente de verdad (ADR 3), los dos grabadores (ADR 4) y el único reloj (ADR 5).

## Los módulos principales

| Módulo | Trabajo |
|---|---|
| `core/pitch.py`, `duration.py` | Tonos de ortografía, tonalidades, intervalos; duraciones como fracciones exactas |
| `core/model.py` | El modelo de partitura: eventos, voces, pentagramas, compases, repeticiones |
| `core/lilypond/` | Lexer, analizador, intérprete, escritor, edición de texto, documento |
| `core/bars.py`, `timing.py` | Cortar el tiempo en barras; mapa de tempo, orden de reproducción |
| `core/playback.py` | Partitura para notas que suenan cronometradas |
| `core/metronome.py`, `transport.py`, `looping.py` | Clics y cuenta atrás; jugar, buscar, tempo; bucle y rampa de tempo |
| `core/engraving/`, `engraved.py` | El diseño del grabador en vivo; Resultado grabado del LilyPond |
| `core/practice/` | Notas esperadas, seguidores, evaluación, calibración, estadísticas de debilidades, sugerencias |
| `core/recording.py` | Notas tocadas en vivo convertidas en partitura |
| `core/importers/`, `core/exporters/` | MusicXML, MIDI, látex en; MusicXML fuera |
| `core/instruments.py`, `tuning.py` | Gamas de instrumentos; afinador matemáticas y cuerdas |
| `core/library.py` | Metadatos de piezas de la biblioteca |
| `core/midifile.py` | Un escritor de archivos MIDI estándar mínimo |

## Las otras capas

| Capa | Ejemplos |
|---|---|
| `dsp/` | `synth.py` (voces integradas), `sf2.py` y `soundfont.py` (archivos SoundFont 2), `switching.py`, `offline.py` (renderizado a muestras), `pitch.py` (YIN), `click.py` |
| `adapters/` | `audio.py` (tarjeta de sonido), `midi.py`, `lilypond.py`, `omr.py` (Audiveris), `mp3.py` (LAME), `updates.py` |
| `services/` | `session.py`, `player.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (el cableado; `window_parts.py` construye sus partes, los archivos `*_controller.py` mantienen sus características), las páginas, `staff_editor.py` (gestos del personal para editar texto), `score_view.py`, `theme.py`, `tutorial.py` |

El estado mutable vive en unos pocos servicios; el modelo en `core` está congelado (clases de datos `slots`).
