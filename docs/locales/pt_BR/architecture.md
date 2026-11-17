# Arquitetura

O Euterpes é organizado em cinco camadas, e um teste (`tests/test_architecture.py`) reprova a compilação quando uma importação viola uma regra.

```text
ui/         Widgets Qt. O único pacote que importa widgets PySide6.
services/   Casos de uso sem Qt: documento aberto, reprodução, prática, importação.
adapters/   Hardware e programas externos: placa de som, portas MIDI, LilyPond, mecanismos OMR.
dsp/        Processamento de sinais com numpy: vozes do sintetizador, cliques, rastreamento de altura.
core/       O domínio em Python puro, apenas biblioteca padrão: subconjunto LilyPond, modelo de
            partitura, temporização, layout de gravação, lógica de prática e portas.
```

- `core` importa somente a biblioteca padrão.
- `dsp` importa numpy e `core`.
- `adapters` importam sua biblioteca de terceiros, `core` e `dsp`; nunca Qt.
- `services` importam somente `core`. Recebem adaptadores como argumentos do construtor.
- `ui` pode importar tudo. Nada importa `ui`, exceto `app.py`, a raiz de composição.

Cada dependência externa — relógio, placa de som, porta MIDI, sintetizador, gravador para impressão e mecanismos de reconhecimento — é uma pequena `Protocol` em `core/ports.py`, com um dublê nos testes. Isso permite testar todo o programa sem hardware e portá-lo reescrevendo apenas `adapters/` e `ui/`.

As decisões por trás dessa estrutura estão nos [registros de decisão](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): a pilha (ADR 1), as camadas (ADR 2), o texto como fonte única da verdade (ADR 3), os dois gravadores (ADR 4) e o relógio único (ADR 5).

## Módulos do core

| Módulo | Função |
|---|---|
| `core/pitch.py` | Alturas com grafia, intervalos, armaduras de clave, números MIDI |
| `core/duration.py` | Durações notadas como frações exatas de uma semibreve |
| `core/model.py` | O modelo da partitura: eventos, vozes, pautas, compassos, repetições |
| `core/bars.py` | Divisão do tempo escrito em compassos |
| `core/timing.py` | Mapa de andamento, ordem de reprodução, compassos e batidas |
| `core/playback.py` | Conversão da partitura em notas sonoras temporizadas |
| `core/metronome.py` | Sequências de cliques, contagem inicial, marcação de andamento |
| `core/transport.py` | Reproduzir, pausar, buscar posição, repetir trecho, escala de andamento, manter |
| `core/midifile.py` | Gravador mínimo de arquivos MIDI padrão |
| `core/lilypond/` | Analisador léxico, parser, interpretador, escritor, edições, documento |
| `core/engraving/` | Layout do gravador ao vivo |
| `core/practice/` | Notas esperadas, seguimento, avaliação, segmentação |
