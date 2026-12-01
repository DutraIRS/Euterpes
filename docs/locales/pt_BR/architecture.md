# Arquitetura

O Euterpes tem cinco camadas, e um teste (`tests/test_architecture.py`) quebra a compilação quando
uma importação viola uma regra.

```text
ui/         Widgets Qt. Único pacote que importa widgets do PySide6.
services/   Casos de uso sem Qt: documento aberto, reprodução, prática, gravação, importação.
adapters/   Hardware e programas externos: placa de som, portas MIDI, LilyPond, Audiveris, MP3.
dsp/        Sinais com numpy: vozes, soundfonts, cliques e rastreamento de altura.
core/       Domínio em Python puro, só biblioteca padrão: subconjunto LilyPond, modelo de
            partitura, tempo, layout de gravação, lógica de prática e portas.
```

- `core` importa somente a biblioteca padrão.
- `dsp` importa numpy e `core`.
- `adapters` importa sua biblioteca de terceiros, `core` e `dsp`; nunca Qt.
- `services` importa somente `core` e recebe adaptadores como argumentos do construtor.
- `ui` pode importar tudo. Nada importa `ui`, exceto `app.py`, a raiz de composição, e `cli.py`, que
  desenha imagens offscreen pelo painter do gravador.

Cada dependência externa (relógio, placa de som, porta MIDI, sintetizador, gravador de impressão,
mecanismos de reconhecimento e codificador MP3) é uma pequena `Protocol` em `core/ports.py`, com
dublê nos testes. Assim, o programa inteiro é testado sem hardware.

Três regras moldam o código:

1. **O texto é a verdade.** Uma partitura é um `.ly`. Edições na pauta são funções puras que
   devolvem edições de texto (`core/lilypond/note_edits.py`, `editing.py`); o modelo nunca é alterado
   e regravado.
2. **Tempo exato.** Posições e durações escritas são `Fraction` de uma semibreve. Viram segundos
   `float` somente na borda.
3. **Portas, não hardware.** Uma porta é acrescentada junto com seu primeiro usuário.

As decisões estão nos [registros de
decisão](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): pilha (ADR 1), camadas (ADR 2),
texto como fonte única (ADR 3), dois gravadores (ADR 4) e um relógio (ADR 5).

## Módulos do núcleo

| Módulo | Função |
|---|---|
| `core/pitch.py`, `duration.py` | Alturas escritas, tonalidades e intervalos; durações exatas |
| `core/model.py` | Modelo: eventos, vozes, pautas, compassos e repetições |
| `core/lilypond/` | Lexer, parser, interpretador, escritor, edições de texto e documento |
| `core/bars.py`, `timing.py` | Divisão em compassos; mapa de andamento e ordem de reprodução |
| `core/playback.py` | Partitura convertida em notas sonoras temporizadas |
| `core/metronome.py`, `transport.py`, `looping.py` | Cliques e contagem; tocar, buscar e andamento; repetição e aceleração |
| `core/engraving/`, `engraved.py` | Layout do gravador ao vivo; resultado do LilyPond |
| `core/practice/` | Notas esperadas, seguidores, avaliação, calibração, estatísticas e sugestões |
| `core/recording.py` | Notas tocadas ao vivo transformadas em partitura |
| `core/importers/`, `core/exporters/` | MusicXML, MIDI e LaTeX na entrada; MusicXML na saída |
| `core/instruments.py`, `tuning.py` | Extensões; matemática e cordas do afinador |
| `core/library.py` | Metadados das peças da biblioteca |
| `core/midifile.py` | Escritor mínimo de Standard MIDI File |

## As outras camadas

| Camada | Exemplos |
|---|---|
| `dsp/` | `synth.py` (vozes), `sf2.py` e `soundfont.py`, `switching.py`, `offline.py`, `pitch.py` (YIN), `click.py` |
| `adapters/` | `audio.py`, `midi.py`, `lilypond.py`, `omr.py` (Audiveris), `mp3.py` (LAME), `updates.py` |
| `services/` | `session.py`, `player.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (ligação; `window_parts.py` monta as partes e `*_controller.py` guarda recursos), páginas, `staff_editor.py`, `score_view.py`, `theme.py`, `tutorial.py` |

Estado mutável fica em poucos serviços; o modelo em `core` é congelado (`slots` dataclasses).
