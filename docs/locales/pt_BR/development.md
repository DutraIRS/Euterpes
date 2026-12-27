# Desenvolvimento

## Configurar

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(No Linux e macOS: `.venv/bin/python`.) Python 3.12 ou posterior. Tudo é instalado dentro de
`.venv`; nada entra no Python do sistema.

Para importar digitalizações a partir do código-fonte, execute uma vez
`.venv\Scripts\python tools\fetch_engines.py`: ele baixa para `engines/homr` os três modelos com
que o homr lê música e os três com que o RapidOCR lê palavras, cada um recusado se o SHA-256 não
conferir. Os scripts de empacotamento o executam antes de compilar.

No Linux, dois pacotes de sistema vêm antes: cabeçalhos ALSA, porque `python-rtmidi` não tem wheel
para Linux e é compilado na instalação, e PortAudio para o som (Debian e Ubuntu:
`sudo apt install libasound2-dev libportaudio2`). `bash packaging/build-linux.sh` constrói a pasta
do aplicativo, o `.tar.gz` e o `.deb`; `packaging/make_appimage.sh` transforma a pasta em AppImage.

## Executar

```
.venv\Scripts\python -m euterpes            # o aplicativo
.venv\Scripts\python -m euterpes piece.ly   # abrir arquivo
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` verifica, sem janela, se todas as partes importam e funcionam. A compilação o executa
no programa empacotado.

## Verificações

Execute tudo antes de cada commit; a CI executa o mesmo conjunto.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**: testes unitários, de propriedade (Hypothesis), golden, arquitetura e contrato, com
  cobertura de ramificações (limite: 85%, e 90% para `euterpes/core`). Os testes espelham o pacote:
  `tests/core/test_model.py` para `core/model.py`. Construtores comuns ficam em
  `tests/builders.py`; dublês das portas, em `tests/fakes.py`. Testes da UI rodam offscreen.
- **ruff**: lint com regras de docstring (estilo Google) e limite de complexidade 10 por função.
- **mypy**: estrito, sobre `euterpes/core`, `euterpes/services` e `euterpes/mobile.py`.

A CI também audita as dependências em busca de vulnerabilidades conhecidas (`pip-audit`) e compila
o aplicativo Android com seus testes unitários em Kotlin (veja
[Euterpes no Android](android.md#compilar)).

Marcadores: `-m "not lilypond"` ignora testes que precisam do LilyPond; `-m hardware` executa apenas
os que precisam de dispositivo real.

`tests/test_architecture.py` impõe as camadas. Execute-o depois de acrescentar qualquer importação.

### Verificar na janela real, não só em testes

Uma suíte verde prova pouco sobre o que a pessoa vê: muitos testes de UI verificam números, não a
tela. Um recurso só está pronto quando usado na janela real e inspecionado.

- **Capturas offscreen legíveis** precisam de `QT_QPA_PLATFORM=offscreen` e
  `QT_QPA_FONTDIR=C:/Windows/Fonts`; sem o segundo, cada letra fica como caixa vazia.
- **Nunca toque em suas preferências**: defina `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` e
  `LOCALAPPDATA=<scratch>/local` antes de importar Qt. A suíte e `tools/screenshots.py` já fazem isso.
- **Use como uma pessoa**: crie
  `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`, exiba e
  use cliques e teclas `QTest` nos componentes reais. Avance com `clock.advance(dt)` e
  `window._tick()`. Leia o texto da sessão e o que `RecordingSynth` recebeu, salve
  `window.grab()` e veja a imagem.
- **Teste os limites**: duas pautas, acordes, pausas, ligaduras, quiálteras, primeira e última nota,
  modos Páginas, Rolagem e Acompanhar, zoom, outro tema, peça grande da biblioteca, Desfazer e Refazer.

## O que fica no disco

Congelado em 0.9.0, a primeira beta: toda versão posterior lê esses dados, e mudanças exigem
migração. `tests/test_formats.py` falha quando um formato quebra.

| O quê | Onde | Versão |
|---|---|---|
| Uma partitura | arquivo `.ly` | A própria do LilyPond |
| Uma peça da biblioteca | `metadata.json` ao lado da partitura, em pasta nomeada pela peça | `format`, 1 (arquivo sem ele é 1); campos novos são preservados |
| Uma rodada gravada | `take.json` e `microphone.wav` | `format`, 1 |
| Histórico de prática | `practice-progress.json` | `version`, 1; arquivo de versão posterior é deixado; ilegível vira `.unreadable` |
| Preferências | QSettings: chaves de `euterpes/settings.py` | nenhuma chave removida ou com outro tipo |

Partituras, metadados e histórico são salvos com `core.files.write_safely`: inteiro ou nada.

## Ferramentas

| Ferramenta | Função |
|---|---|
| `tools/screenshots.py <folder>` | Renderiza cada página real, clara e escura, em PNG. |
| `tools/build_site.py` (`python -m tools.build_site`) | Gera `docs/` e o site em `website/`. |
| `tools/fetch_engines.py` | Os modelos do homr e do seu leitor de texto, fixados por SHA-256, em `engines/`. |
| `tools/accuracy/benchmark.py train` (ou `test --at COMMIT`) | Lê o benchmark da importação de música impressa: um conjunto de treino e um de teste (`tools/accuracy/benchmark.json`), cada um com digitalizações de impressos reais, peças sintéticas e PDFs do Mutopia, os dois últimos lidos como digitalização e a partir dos sinais do próprio PDF. Cada peça é lida em um processo próprio e guardada assim que é lida, de modo que uma execução interrompida continua de onde parou. `--at COMMIT` lê com o programa de um commit, `--compare` põe duas colunas lado a lado, peça por peça. O conjunto de teste é fechado: só é lido para uma versão, com um programa já em commit, e nenhuma de suas peças é nomeada. |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | Uma peça ou um tipo de peça do conjunto de treino, com o que a leitura perdeu ou inventou. |
| `tools/accuracy/accuracy_table.py` | Imprime os números mais recentes de cada coluna, guardados em `ACCURACY-TABLE.csv`: uma execução de `benchmark.py` põe ali cada coluna que lê. |
| `tools/accuracy/release_record.py VERSION RUN` | Publica o que uma versão lê: `tools/accuracy/releases/VERSION.json` e `ACCURACY.md`. Recusa quando um número é menor que na versão anterior. |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | Peças novas para o benchmark: música composta ao acaso a partir de uma semente e gravada pelo LilyPond, para que o leitor seja testado em peças nas quais nunca foi corrigido. |
| `tools/i18n.py extract`, `check`, `merge`, `rename` | Reúne o texto da interface em `messages.json`; aponta traduções ausentes, obsoletas e quebradas; acrescenta as traduções de um arquivo JSON; mantém as traduções de um texto reescrito. |
| `tools/make_icon.py`, `make_smufl_subset.py` | O ícone e o subconjunto da fonte musical. |

A documentação fica em `docs/`; traduções, em `docs/locales/<code>/`. O site é gerado, e é
reconstruído a partir de `docs/` sempre que `main` muda (`.github/workflows/pages.yml`); enquanto a
versão em `main` não estiver publicada, ele espera, e é reconstruído quando ela é publicada. Não
edite HTML manualmente e inclua `website/` reconstruído em alterações de documentação. Limite
afirmações ao que código e testes demonstram.

## Compilar os pacotes do Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Executa testes, cria pasta PyInstaller, ZIP portátil (`dist\Euterpes-Portable.zip`) e instalador
Inno Setup (`dist\Euterpes-Setup.exe`, requer Inno Setup 6), além do `--self-test` empacotado. Também
leva `euterpes-cli.exe` ao lado de `Euterpes.exe`.

## Testar o instalador

Depois de compilar:

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

O script nunca toca no seu Euterpes. Cria um instalador de teste a partir de `dist\Euterpes` com
outro nome (*EuterpesProbe*, com entrada, chave e pasta próprias), instala silenciosamente numa pasta
temporária, executa o autoteste com os ajustes ali, verifica atalhos e desinstalação, remove e confere
o que restou. Com `-DeleteData`, remove biblioteca descartável, configurações e dados do teste. Com
`-Interactive`, a desinstalação passa pelas janelas: `packaging\test_data_form.py` responde “remover
completamente?”, verifica a caixa limpa, marca-a com `-DeleteData`, confirma, salva a imagem e fecha
a mensagem. Envia mensagens à janela, sem mover o mouse, embora elas apareçam por um instante. Ao
fim, compara seus ajustes reais com uma cópia inicial e falha se mudaram. Registro e imagem ficam na
pasta temporária. `-Soundfont light|standard|best` também testa o download.

## Percurso por um módulo

Acrescentar um recurso normalmente toca, nesta ordem:

1. `core/`: lógica de domínio, com testes unitários e de propriedade.
2. `services/`: caso de uso, com dublês nos testes.
3. `adapters/`: hardware ou programa real, com testes de contrato contra o dublê.
4. `ui/`: componentes, testados offscreen.
5. `docs/` e `CHANGELOG.md`.

Veja [Arquitetura](architecture.md).
