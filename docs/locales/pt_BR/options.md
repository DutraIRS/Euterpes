# Opções

**Opções** (a engrenagem no fim da barra lateral, *Ajuda ▸ Opções…* ou **Ctrl+,**) reúne todas as
preferências do Euterpes. Como nas janelas de configuração do próprio Windows, uma mudança espera
até você pressionar **Aplicar** (desativado até algo mudar) ou **OK**, que aplica e fecha;
**Cancelar**, Esc ou o botão de fechar da janela descartam o que não foi aplicado. Assim, ajustar um
número passo a passo, como o tamanho da partitura impressa, redistribui uma partitura grande uma
única vez. Botões que agem sobre arquivos na hora, como adicionar, baixar ou excluir um soundfont ou
escolher a pasta da biblioteca, continuam valendo imediatamente. Escolhas também disponíveis em
outros lugares — como as opções da prática no painel de prática ou o modo de página na aba Exibir —
são a mesma configuração: alterá-las em um lugar atualiza o outro.

## Geral

- **Idioma** da interface. Vale a partir da próxima abertura.
- **Nomes das notas**: **Letras** (C D E F G A B), **Letras alemãs** (C D E F G A H, com B para
  B♭) ou **Solfejo** (Dó Ré Mi Fá Sol Lá Si, com Dó sempre sendo C). Muda os nomes exibidos — por
  exemplo, a nota arrastada, as teclas da janela Transpor, o afinador (inclusive o seu Lá4) e as listas de notas fora da extensão. O texto próprio da partitura
  mantém os nomes do LilyPond.
- **Biblioteca**: onde ficam suas peças. **Mudar…** a move para outra pasta (veja [A
  biblioteca](library.md)).
- **Começar com a peça aberta da última vez**, desligado no início; senão o programa abre no
  *Epitáfio de Seikilos*.
- **Procurar atualizações ao iniciar**: a única requisição que o Euterpes faz por conta própria (veja
  [Privacidade](privacy.md)).
- **Guardar uma cópia da partitura dentro dos arquivos exportados**, ativado inicialmente: PDF,
  imagem, MIDI, MusicXML ou áudio podem ser reabertos aqui sem perdas ([Importar e
  exportar](import-export.md#uma-copia-da-partitura-em-cada-arquivo)). Quem receber o arquivo
  também recebe a cópia.
- **Avisar o que um formato não guarda antes de exportar**, ativado inicialmente ([O que
  cada formato guarda](import-export.md#o-que-cada-formato-guarda)).
- **Programa LaTeX (opcional)**: o programa que compõe os blocos de texto LaTeX (pdflatex, xelatex
  ou tectonic), quando o Euterpes não o encontra sozinho.

## Aparência

- **Tema** do programa: seguir o Windows (no Linux, seguir o sistema), claro, escuro, sépia,
  meia-noite, preto ou alto contraste. **Preto** é o tema escuro sobre preto verdadeiro: numa tela OLED, os pixels pretos se apagam,
  economizando energia e dando mais profundidade no escuro.
- **Cor de destaque**, **Cor do texto**, **Cor dos links** e **Cor da seleção**: suas cores sobre
  qualquer tema escolhido. A cor dos links vale para links, como os cartões do tutorial; a da
  seleção vale para texto e notas selecionados. Sem escolhas próprias, links e seleção usam a cor de
  destaque. Clique na amostra para escolher; o programa a adota ao Aplicar e a mantém, inclusive ao
  trocar o tema. **Usar a cor do tema** restaura a cor original. Texto sobre o destaque e a seleção fica preto
  ou branco, conforme a melhor leitura.
- **Tema da partitura**: cores do papel e da tinta, separadas do tema do programa.
- **Tamanho do texto no editor**, e se linhas longas **quebram na borda da janela**.

## Acessibilidade

- **Tamanho do programa**, de 100 % a 200 %, em passos de 10 %: o programa inteiro, suas janelas e
  suas palavras, desenhados maiores ou menores. Vale a partir da próxima abertura, como o idioma, e o
  programa se oferece para reiniciar quando você escolhe um. Um tamanho definido com
  `QT_SCALE_FACTOR` no ambiente vale mais que esta escolha, então ele não pergunta nada enquanto
  houver um definido.
- **Movimento calmo**, uma única chave que para todo movimento que o programa faz por conta própria:
  a nota no cursor deixa de pulsar, o acorde que a música espera na prática mantém o tamanho em vez
  de respirar, as notas que você acerta não tremem nem estouram (sem halo, brilho, faíscas,
  estrelas, corações ou fogos de artifício), um cursor saltitante fica parado como um ponto ou um
  emoji, e o contorno do foco do tutorial permanece imóvel em vez de pulsar. Nada do que a própria
  música faz é afetado: o cursor continua seguindo a música, e o pêndulo do metrônomo tem a sua
  própria chave.
- **Cores do resultado**: como a prática mostra como foi uma nota, na partitura e nas contagens do
  painel. As cores do próprio tema dizem verde para no tempo, âmbar para adiantada ou atrasada,
  vermelho para errada e roxo para perdida. O outro conjunto, para olhos que não distinguem
  vermelho de verde, diz **azul** para no tempo, **amarelo ou ocre** para adiantada ou atrasada e
  **laranja** para errada — um conjunto para temas claros e outro para escuros. Uma nota perdida
  mantém a cor nos dois.
- **Sob o mouse: dizer o nome da nota sob o mouse**, ativado inicialmente: em Editar, uma pequena
  etiqueta dá o nome da nota, seu compasso e seu tempo.

Os temas estão na página Aparência, e as cores das notas, para lê-las, estão na página Visão da
partitura. O controle sobre o qual o teclado age fica sempre visível: botões, caixas de seleção,
linhas de lista e abas ganham um anel quando têm o foco, e os campos de texto mantêm o sublinhado.

## Visão da partitura

- **Papel**, de pé ou deitado, ou tamanho **personalizado**; **margens da página**; **espaço entre
  as linhas de música**, **entre pautas**, **entre título e subtítulo** e **acima do compositor**. A exibição em
  páginas e a exportação PDF seguem esses ajustes. Quando o arquivo define o próprio espaço entre linhas ou pautas, ou a própria folha e margens no `\paper`, vale o dele, na tela como no PDF.
- **Tamanho da partitura impressa** muda o tamanho físico da música no papel e no PDF, independentemente do zoom da tela. 100% é o tamanho que o arquivo define com `set-global-staff-size` ou, sem isso, o automático; uma porcentagem maior pode precisar de mais páginas. Um sistema alto demais para a folha escolhida é reduzido para caber.
- **Números de página, cabeçalho e rodapé**: onde fica o número da página (em cima à direita, em cima ou embaixo no centro, embaixo à direita, ou nenhum), o número da primeira página e se ela tem um, um **cabeçalho** para as páginas depois da primeira e um **rodapé** para todas. Neles, `{title}`, `{composer}` e `{page}` representam o título, o compositor e o número da página. O que o próprio arquivo define prevalece: `first-page-number` e `print-first-page-number`, o lugar em que o markup do cabeçalho ou do rodapé põe o número da página (nenhum, se ele redefine os cabeçalhos sem o número) e as linhas do seu `oddFooterMarkup`, que substituem o rodapé escrito aqui.
- Os nomes dos instrumentos seguem o arquivo, como o LilyPond os imprime: o `instrumentName` de uma pauta fica antes da primeira linha, seu `shortInstrumentName` (do bloco `\with` ou de um `\set Staff.shortInstrumentName` inicial) antes das seguintes, e nada quando ela não tem. A primeira linha começa recuada da margem pelo `indent` do bloco `\paper` do arquivo, e as outras por `short-indent`, quando o arquivo os define; senão, cada linha recua o quanto os seus próprios nomes pedem. **Repetir o nome completo dos instrumentos quando não houver nome curto**, desligado no início, põe o nome completo antes de cada linha de uma pauta sem nome curto.
- **Mostrar a partitura como** uma rolagem contínua, páginas uma de cada vez ou uma linha com a música
  passando pelo cursor.
- **Espaçar as notas pelo tempo**, para o cursor se mover a uma velocidade constante.
- **Colorir as notas para lê-las**: *Colorir sustenidos e bemóis* pinta toda nota alterada — cabeça,
  sinal, haste, bandeirola, pontos e seu próprio trecho da barra que a une às vizinhas — na cor dos sustenidos
  ou bemóis; *Colorir cada nota pelo nome* dá uma cor própria a cada Dó, Ré etc. Uma nota em acorde
  mantém a cor apenas em sua cabeça, salvo se todas as notas do acorde compartilharem a cor. Cada cor
  pode ser alterada pela amostra.

## Praticar

- **Modo de prática**: *Esperar por mim* (a partitura espera por cada nota certa) ou *Manter o
  andamento*.
- **Tocar com**: as teclas na tela e no computador, o microfone ou um teclado MIDI escolhido no
  painel de prática.
- **Ouvir também a minha parte**, **fazer soar as notas que toco**, **aceitar a nota certa em
  qualquer oitava**, **gravar cada rodada de prática, para revê-la**.
- O que a partitura mostra durante a execução: as notas tocadas como **sombras**, a nota no cursor
  **pulsando**, **quanto cada nota foi sustentada**.
- **A repetição começa mais lenta e depois acelera**: onde uma repetição lenta começa e quanto acelera
  a cada volta. Os compassos da repetição pertencem à peça e são escolhidos no painel de prática.
- **Sincronia**: o **atraso de entrada** e o **pêndulo** que oscila com os cliques, e o **metrônomo atrás da partitura** com o seu tamanho.
- **A nota acertada**: a cabeça **pulsa**; ou a **nota inteira cresce e treme**, depois volta ao
  normal.
- **Explosões em cada nota acertada**: halo crescente, aura brilhante, faíscas voadoras, estrelas que
  piscam, corações flutuantes. **Fogos de artifício** formam um grupo próprio.
- **Cores dos efeitos**: o halo e o brilho sempre usam a cor do resultado da nota; faíscas, estrelas,
  corações e fogos usam a **paleta** escolhida: arco-íris (todas as cores, mudando de nota em nota),
  quente, fria, pastel, dourada ou **minhas três cores**, escolhidas nas amostras.
- **O cursor**: estilo (barra, ponto, ponto saltitante, emoji ou emoji saltitante), emoji e tamanho.

## Som

- **Silenciar o programa inteiro** e **manter o microfone fechado**, independentemente do que o
  solicite. Os dois botões à direita da barra inferior fazem o mesmo.
- **Microfone**: o que escuta, ou *Igual ao sistema*. Um microfone conectado depois aparece na
  lista quando o programa é aberto de novo.
- **Contagem antes de tocar**, em compassos: 0 inicia a música imediatamente.
- **Altura do Lá4 no afinador**, de 400 a 480 Hz.
- **Atrasar o cursor para acompanhar o som**: quanto o cursor, os pêndulos e outras exibições do pulso esperam pelo som.
  Uma placa de som toca um pouco depois de receber o áudio; sem esse ajuste, o cursor passa uma
  nota, ou o pêndulo chega à ponta, pouco antes de você ouvi-la. **Automático** espera pelo tempo
  informado pela placa; se o som ainda parecer atrasado, aumente (até 500 ms) enquanto a música ou o
  metrônomo toca até coincidirem. Isso não muda quando as notas soam nem como sua execução é
  avaliada na prática.
- **Soundfonts** para a música e o tom do afinador (veja [Seus próprios
  soundfonts](soundfonts.md)), e o local do LilyPond (veja [Gerar a partitura com o LilyPond](lilypond.md)).

## Mantido onde você usa

Algumas escolhas são lembradas pela página que as usa, não pelas Opções: tamanho e posição da
janela, arquivos recentes, zoom, texto ao lado da partitura e sua largura, faixa recolhida,
escolhas de Configuração na aba Praticar à mostra ou recolhidas,
compassos da repetição, escolhas de cada exercício da página Praticar, andamento e tempos da página Metrônomo, instrumento, nota e comparação da
página Afinador e progresso da aventura.
