# Linha de comando

`euterpes-cli` faz sem janela o que o programa faz com uma. Ele é instalado ao lado de
`Euterpes.exe` (e como `euterpes-cli` com `pip install`) e foi feito para scripts e trabalho em
lote: verificar uma pasta de partituras, converter vários MusicXML ou renderizar o áudio de uma
biblioteca.

```
euterpes-cli check piece.ly                      # problemas; código 1 se houver algum
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MEI, ABC, MIDI, LaTeX, digitalização ou gravação
euterpes-cli convert take.mp3 -o take.musicxml   # qualquer formato em qualquer outro, via LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # som (.wav, .flac, .mp3 ou .ogg); --soundfont your.sf2 para o seu próprio
euterpes-cli --json check *.ly                   # respostas JSON, para scripts
euterpes-cli info piece.ly                       # títulos, fórmula de compasso, tonalidade, andamento, duração, pautas
euterpes-cli transpose piece.ly --to Bb -o b.ly  # para uma tonalidade, ou --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # uma pauta própria; sem --staff, lista as pautas
euterpes-cli library list                        # biblioteca, organizada nas pastas
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## Comandos

- **check** lê cada partitura e lista o que não conseguiu entender, com linha e coluna. Com
  `--left-out`, também lista, como observações que não fazem a verificação falhar, as configurações e
  comandos que o texto preserva, mas que a partitura nem mostra nem toca. Coisas que o leitor
  preserva, mas não desenha, não são problemas. Um comando desconhecido é aviso, a menos que o arquivo
  use `\include` em outro que possa defini-lo. A chamada de um dos [comandos silenciosos](score-text.md#silent-commands) próprios do Euterpes em um arquivo sem o bloco que os define é um aviso: o LilyPond não conseguiria executar esse arquivo.
- **convert** importa um arquivo de outro tipo e escreve texto LilyPond em `-o` ou na saída padrão;
  quando `-o` indica outro formato (`.musicxml`, `.mid`, `.pdf`, `.mp3`, tudo que `export` produz), a
  música segue para ele. `--piece N` escolhe um fragmento de um arquivo LaTeX com vários, uma melodia de um cancioneiro ABC, uma peça de um arquivo MEI ou uma parte de um PDF que imprime várias.
  Digitalizações (PDF, PNG, JPG, TIFF, SVG) são lidas pelo [homr](https://github.com/liebharc/homr),
  incluído no Euterpes; gravações (WAV, MP3, FLAC, Ogg) são transcritas como uma voz. Um arquivo exportado pelo
  Euterpes devolve a partitura exatamente ([a cópia dentro dele](import-export.md#uma-copia-da-partitura-em-cada-arquivo)). De uma digitalização são indicados os compassos a comparar com a página (`doubtful_bars` com `--json`), as páginas das quais nenhuma música foi lida (`unread_pages`) e o que falta em uma página quando o leitor das palavras ou de um dos sinais falhou (`left_out`: a página e o que falta), seja qual for o formato indicado por `-o`; se ele indicar um formato diferente de LilyPond, também é dito o que esse formato não consegue guardar (`loses`).
- **export** escreve uma imagem (`.pdf`, `.png`, `.jpg`, `.svg`), MIDI, áudio (`.wav`, `.flac`,
  `.mp3`, `.ogg`), MusicXML (`.musicxml` ou `.xml`) ou uma cópia do texto, conforme o sufixo de `-o`. O arquivo carrega uma
  cópia da partitura, salvo com `--no-copy`, e o que o formato não pode guardar desta partitura é
  indicado no erro padrão (em `"loses"` com `--json`).
  Um PDF traz todas as partituras de um `\book`, uma depois da outra, na folha e com as margens
  definidas pelo `\paper` do arquivo; os outros formatos ficam com a primeira.
  Imagens são pintadas pelo motor de notação do
  próprio programa; com `--engraver lilypond`, `.pdf`, `.png` ou `.svg` é gerado pelo [LilyPond](lilypond.md)
  (forneça `--lilypond PATH` quando ele não estiver no PATH). Imagens de várias páginas viram
  `name-1`, `name-2` e assim por diante.
- **render** escreve a execução como WAV de 16 bits, como FLAC com as mesmas amostras em cerca de
  metade do espaço quando `-o` termina em `.flac`, como MP3 mono de 192 kbit/s a 44,1 kHz quando
  `-o` termina em `.mp3`, ou como Ogg Vorbis quando termina em `.ogg`. MP3 exige o codificador
  `lameenc` e Ogg o pacote `soundfile`, distribuídos com o programa; se um deles faltar, o comando
  informa e sai com 1. `--soundfont FILE.sf2` usa o seu próprio
  [soundfont](soundfonts.md) (`--preset BANK:PROGRAM`, por padrão o primeiro); arquivo inutilizável é
  informado e sai com 1.
- **info** informa o conteúdo de uma partitura: título e compositor, número de compassos, fórmulas
  de compasso, tonalidade, indicações de andamento, duração em segundos, o número de problemas no texto e,
  para cada pauta, nome, notas mais grave e mais aguda e, se tiver nome de instrumento, quantas notas
  saem da extensão.
- **transpose** escreve a partitura transposta com `--to` para uma tonalidade (`D`, `Bb`, `F#m`,
  `c minor`) ou por um `--interval`: qualidade e número, para cima ou para baixo, como `"up M3"`,
  `"down P5"`, `+m2` ou `--interval=-A4` (P justo, M maior, m menor, A aumentado, d diminuto). As
  armaduras também mudam; o restante do texto é preservado como estava.
- **part** lista as pautas de uma partitura ou, com `--staff` e o número ou nome de uma pauta,
  escreve-a como partitura própria: o texto sem as demais pautas, preservando ligaduras, letras e
  cabeçalho, como *Extrair parte* na aba Instrumentos.
- **library** trabalha na [biblioteca](library.md), a própria do programa, a menos que
  `--root FOLDER` indique outra. `list` mostra cada peça em suas pastas; `add FILE` adiciona um `.ly` ou
  qualquer arquivo que `convert` leia, com PDF, MIDI e áudio; `--folder` escolhe a pasta
  (`romantic/chopin`, em kebab-case), e `--title` e `--composer` substituem o que o arquivo diz;
  `move PIECE-OR-FOLDER INTO` move uma peça (pelo slug) ou pasta, sendo `/` o nível superior;
  `render-audio` renderiza novamente o áudio de cada peça.

`--version` imprime a versão e sai. `--json` vem antes do comando. Um comando que grava um arquivo responde com um objeto como `{"ok": true, "written": "piece.pdf"}`; `info`, `part` sem `--staff` e `library list` respondem com o que encontraram, e `check` com os problemas de cada arquivo. Uma falha é `{"ok": false, "error": "..."}`.

## Códigos de saída

| Código | Significado |
|---|---|
| 0 | Tudo ocorreu bem. |
| 1 | Uma partitura tem problemas, falta um arquivo ou não foi possível criar um arquivo. |
| 2 | Os argumentos estavam incorretos. |

Nada é enviado: a linha de comando lê e escreve somente os arquivos que você indicar.
