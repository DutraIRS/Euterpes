# Arquitectura

Euterpes consta de cinco capas, y una prueba (`tests/test_architecture.py`) hace fallar la compilación cuando una importación infringe una regla.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, OMR engines.
dsp/        Signal processing with numpy: synthesiser voices, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` importa únicamente la biblioteca estándar.
- `dsp` importa numpy y `core`.
- `adapters` importan su biblioteca de terceros, `core` y `dsp`; nunca Qt.
- `services` importan únicamente `core`. Reciben los adaptadores como argumentos del constructor.
- `ui` puede importar cualquier capa. Nada importa `ui`, salvo `app.py`, la raíz de composición.

Cada dependencia externa —el reloj, la tarjeta de sonido, el puerto MIDI, el sintetizador, el grabador de partituras y los motores de reconocimiento— es un `Protocol` pequeño en `core/ports.py`, con una implementación falsa en las pruebas. Esto permite probar todo el programa sin hardware y adaptarlo reescribiendo solo `adapters/` y `ui/`.

Las decisiones que sustentan esta estructura están en los [registros de decisiones](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): la pila (ADR 1), las capas (ADR 2), el texto como única fuente de verdad (ADR 3), los dos grabadores (ADR 4) y el reloj único (ADR 5).

## Módulos de `core`

| Módulo | Función |
|---|---|
| `core/pitch.py` | Alturas con escritura, intervalos, armaduras y números MIDI |
| `core/duration.py` | Duraciones notadas como fracciones exactas de una redonda |
| `core/model.py` | El modelo de partitura: eventos, voces, pentagramas, compases y repeticiones |
| `core/bars.py` | División del tiempo escrito en compases |
| `core/timing.py` | Mapa de tempo, orden de reproducción, compases y pulsos |
| `core/playback.py` | Conversión de partitura a notas sonoras temporizadas |
| `core/metronome.py` | Programaciones de clics, cuenta atrás y marcado del tempo |
| `core/transport.py` | Reproducir, pausar, buscar, repetir, escalar el tempo y mantener |
| `core/midifile.py` | Un escritor mínimo de archivos MIDI estándar |
| `core/lilypond/` | Analizador léxico, analizador sintáctico, intérprete, escritor, ediciones y documento |
| `core/engraving/` | Disposición del grabador en vivo |
| `core/practice/` | Notas esperadas, seguidores, evaluación y segmentación |
