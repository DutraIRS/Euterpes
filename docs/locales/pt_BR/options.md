# Opções

**Opções** (a engrenagem no fim da barra lateral, *Ajuda ▸ Opções…* ou **Ctrl+,**) reúne todas as
preferências do Euterpes. Uma mudança vale imediatamente e é mantida; **Fechar** apenas fecha a
janela. Escolhas também disponíveis em outros lugares — como as opções da prática ou o modo de página
na aba Exibir — são a mesma configuração: alterá-las em um lugar atualiza o outro.

## Geral

- **Tema** do programa: seguir o Windows, claro, escuro, sépia, meia-noite, preto ou alto contraste.
  **Preto** é o tema escuro sobre preto verdadeiro: numa tela OLED, os pixels pretos se apagam,
  economizando energia e dando mais profundidade no escuro.
- **Cor de destaque**, **Cor do texto**, **Cor dos links** e **Cor da seleção**: suas cores sobre
  qualquer tema escolhido. A cor dos links vale para links, como os cartões do tutorial; a da
  seleção vale para texto e notas selecionados. Sem escolhas próprias, links e seleção usam a cor de
  destaque. Clique na amostra para escolher; o programa muda na hora e lembra, inclusive ao trocar o
  tema. **Usar a cor do tema** restaura a cor original. Texto sobre o destaque e a seleção fica preto
  ou branco, conforme a melhor leitura.
- **Idioma** da interface. Vale a partir da próxima abertura.
- **Nomes das notas**: **Letras** (C D E F G A B) ou **Solfejo** (Dó Ré Mi Fá Sol Lá Si, com Dó
  sempre sendo C). Muda imediatamente os nomes exibidos — por exemplo, a nota arrastada, as teclas da
  janela Transpor, o afinador e as listas de notas fora da extensão. O texto próprio da partitura
  mantém os nomes do LilyPond.
- **Biblioteca**: onde ficam suas peças. **Alterar…** a move para outra pasta (veja [A
  biblioteca](library.md)).
- **Tamanho do texto do editor**, e se linhas longas **quebram na borda da janela**.
- **Verificar atualizações ao iniciar**: a única ocasião em que o Euterpes usa a rede (veja
  [Privacidade](privacy.md)).
- **Manter uma cópia da partitura dentro dos arquivos exportados**, ativado inicialmente: PDF,
  imagem, MIDI, MusicXML ou áudio podem ser reabertos aqui sem perdas ([Importar e
  exportar](import-export.md#uma-copia-da-partitura-em-cada-arquivo)). Quem receber o arquivo
  também recebe a cópia.
- **Informar o que um formato não pode guardar antes de exportar**, ativado inicialmente ([O que
  cada formato guarda](import-export.md#o-que-cada-formato-guarda)).

## Exibição da partitura

- **Tema da partitura**: cores do papel e da tinta, separadas do tema do programa.
- **Papel**, de pé ou deitado, ou tamanho **personalizado**; **margens da página**; **espaço entre
  linhas**, **entre pautas**, **entre título e subtítulo** e **acima do compositor**. A exibição em
  páginas e a exportação PDF seguem esses ajustes.
- **Tamanho da partitura impressa** muda o tamanho físico da música no papel e no PDF, independentemente do zoom da tela. 100% é o tamanho automático; uma porcentagem maior pode precisar de mais páginas. Um sistema alto demais para a folha escolhida é reduzido para caber.
- **Números de página, cabeçalho e rodapé**: onde fica o número da página (em cima à direita, em cima ou embaixo no centro, embaixo à direita, ou nenhum), o número da primeira página e se ela tem um, um **cabeçalho** para as páginas depois da primeira e um **rodapé** para todas. Neles, `{title}`, `{composer}` e `{page}` representam o título, o compositor e o número da página.
- **Abreviar os nomes dos instrumentos depois da primeira página**, desligado no início: usa o `shortInstrumentName` entre aspas do bloco `\with` de uma pauta ou um `\set Staff.shortInstrumentName` inicial nas páginas seguintes, na exibição de páginas e no PDF. Todos os sistemas da primeira página mantêm o `instrumentName` completo, assim como uma pauta sem nome curto.
- **Mostrar a partitura como** uma rolagem longa, páginas uma de cada vez ou uma linha com a música
  passando pelo cursor.
- **Espaçar as notas pelo tempo**, para o cursor se mover a uma velocidade constante.
- **Colorir as notas para ler**: *Colorir sustenidos e bemóis* pinta toda nota alterada — cabeça,
  sinal, haste, bandeirola, pontos e trecho próprio de uma colcheia agrupada — na cor dos sustenidos
  ou bemóis; *Colorir cada nota pelo nome* dá uma cor própria a cada Dó, Ré etc. Uma nota em acorde
  mantém a cor apenas em sua cabeça, salvo se todas as notas do acorde compartilharem a cor. Cada cor
  pode ser alterada pela amostra.

## Prática

- **Modo de prática**: *Espere por mim* (a partitura espera por cada nota certa) ou *Manter o
  andamento*.
- **Tocar com**: teclas da tela e do computador, microfone ou teclado MIDI escolhido no painel de
  prática.
- **Ouvir também a minha parte**, **soar as notas que toco**, **aceitar nota certa em qualquer
  oitava**.
- O que a partitura mostra durante a execução: as notas tocadas como **sombras**, a nota no cursor
  **pulsando**, **quanto cada nota foi sustentada**.
- **A repetição começa devagar e acelera**: onde um ciclo lento começa e quanto acelera a cada volta.
  Os compassos da repetição pertencem à peça e são escolhidos no painel de prática.
- **Tempo**: **atraso de entrada** e o **pêndulo** que oscila com os cliques.
- **A nota que você toca**: a cabeça **pulsa**; ou a **nota inteira cresce e treme**, depois volta ao
  normal.
- **Efeitos de cada nota tocada**: halo crescente, aura brilhante, faíscas voadoras, estrelas que
  piscam, corações flutuantes. **Fogos de artifício** formam um grupo próprio.
- **Cores dos efeitos**: o halo e o brilho sempre usam a cor do resultado da nota; faíscas, estrelas,
  corações e fogos usam a **paleta** escolhida: arco-íris (todas as cores, mudando de nota em nota),
  quente, fria, pastel, dourada ou **minhas três cores**, escolhidas nas amostras. Cada escolha vale
  na hora.
- **O cursor**: estilo (barra, ponto, ponto saltitante, emoji ou emoji saltitante), emoji e tamanho.

## Som

- **Silenciar o programa inteiro** e **manter o microfone fechado**, independentemente do que o
  solicite. Os dois botões à direita da barra inferior fazem o mesmo.
- **Contagem inicial antes de tocar**, em compassos: 0 inicia a música imediatamente.
- **Altura do Lá4 para o afinador**, de 400 a 480 Hz.
- **Imagem atrás do som**: quanto o cursor, os pêndulos e outras exibições do pulso esperam pelo som.
  Uma placa de som toca um pouco depois de receber o áudio; sem esse ajuste, o cursor passa uma
  nota, ou o pêndulo chega à ponta, pouco antes de você ouvi-la. **Automático** espera pelo tempo
  informado pela placa; se o som ainda parecer atrasado, aumente (até 500 ms) enquanto a música ou o
  metrônomo toca até coincidirem. Isso não muda quando as notas soam nem como sua execução é
  avaliada na prática.
- **Soundfonts** para a música e o tom do afinador (veja [Suas próprias
  soundfonts](soundfonts.md)), e o local do LilyPond (veja [Gravação com o LilyPond](lilypond.md)).

## Mantido onde você usa

Algumas escolhas são lembradas pela página que as usa, não pelas Opções: tamanho e posição da
janela, arquivos recentes, zoom, texto ao lado da partitura e sua largura, fita recolhida,
compassos da repetição, andamento e compassos da página Metrônomo, instrumento, nota e comparação da
página Afinador e progresso da aventura.
