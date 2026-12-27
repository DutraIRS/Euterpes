# Euterpes no Android

O Euterpes funciona em tablets e telefones Android por meio do **Chaquopy**, que incorpora Python em
um aplicativo Android comum: telas nativas em Kotlin e Jetpack Compose, organizadas como no desktop,
acionam o mesmo núcleo Python que o desktop usa, por meio da fachada sem Qt
[`euterpes.mobile`](../../../euterpes/mobile.py). Motivo: [ADR 7](../../adr/007-android-with-chaquopy.md).

## Estado (alfa; tablets primeiro, telefones iniciados)

Verificado num emulador de tablet (1280 × 800 dp, paisagem), nos temas claro e escuro, em 23 de
novembro de 2026:

- **A janela**, como no desktop: a barra lateral de páginas (Doar e Opções no pé), a página e a
  barra inferior (tocar, parar, repetir, solo, andamento de 25 a 400% em passos de 5, metrônomo,
  compasso e tempo, som).
- **Tocar**, como no desktop: fora de Editar, um toque na música põe o cursor na nota que estiver
  ali, e Tocar começa dela. *Repetir* repete os compassos das notas escolhidas, sombreados na
  partitura, até ser desligado; uma edição mantém os mesmos compassos. *Solo* toca uma pauta
  sozinha, ou todas as partes.
- **Soundfonts**, como no desktop (*Opções ▸ Som*): adicione qualquer arquivo SoundFont 2 do
  telefone, ou baixe Leve, Padrão, Melhor ou os divertidos da lista do desktop (o download é
  conferido com o arquivo que a lista indica, e é a única vez que o aplicativo vai à internet, só
  quando você pede). A música toca no som escolhido, cada pauta com seu próprio instrumento quando
  o soundfont o tem; as exportações WAV e MP3 também o usam. O sintetizador do próprio Android não
  consegue carregar um soundfont, por isso o telefone gera primeiro o som da partitura, com o
  sintetizador do desktop, numa thread própria: o som integrado toca até o gerado ficar pronto (uma
  mensagem mostra o progresso), e então lhe dá lugar no mesmo momento da música. O som é escrito à
  medida que é gerado, de modo que uma partitura longa não precisa de mais memória que uma curta.
  Os três últimos sons gerados ficam guardados, e assim tocar a mesma coisa de novo começa na hora.
  As teclas na tela também tocam o som escolhido, na página Praticar, durante a gravação e quando
  se escreve uma nota: suas notas são geradas uma vez em segundo plano quando o soundfont ou o som
  dele é escolhido (meio minuto ou mais) e ficam guardadas, e o som integrado toca até lá.
- **Abrir com e Compartilhar:** um arquivo LilyPond, MusicXML, MEI, ABC, MIDI ou LaTeX aberto num
  gerenciador de arquivos, ou compartilhado por outro aplicativo, abre no Euterpes como uma nova
  partitura. Uma gravação (WAV, MP3, FLAC, Ogg, Opus, M4A ou AAC), compartilhada por um aplicativo
  gravador ou escolhida com *Importar* ou *Adicionar uma peça…*, é ouvida no telefone como o
  desktop ouve uma, e as notas ouvidas viram a partitura: uma só melodia, cantada ou tocada num só
  instrumento, sai melhor. Os próprios decodificadores do Android a transformam em som que o núcleo
  lê, e nada sai do telefone.
  Um arquivo com várias peças, como pode ter um documento LaTeX, pergunta qual usar, como o
  desktop; o mesmo vale para *Importar* e *Adicionar uma peça…*. Um arquivo LilyPond, aberto num
  gerenciador de arquivos ou com *Importar*, abre como ele mesmo, com o texto inalterado, e
  *Salvar* grava nele, como no desktop, onde o Android deixa o Euterpes gravar; em outros casos
  (um arquivo compartilhado por outro aplicativo, por exemplo) *Salvar* o coloca na biblioteca.
  Um arquivo fora da biblioteca guarda seu texto, não suas anotações.
- **Partituras que incluem arquivos:** quando um arquivo LilyPond aberto assim lê outros com
  `\include`, o Android deixa o Euterpes ler apenas o arquivo escolhido, então ele pede a pasta onde
  a partitura está, ou os próprios arquivos. Ele lê cópias deles, guardadas no armazenamento privado
  do aplicativo, lembra a pasta para a próxima vez e nunca escreve nos arquivos incluídos. *Salvar*
  na biblioteca guarda o texto da partitura, sem eles.
- **Escrever:** a faixa (abas Escrever, Marcas, Partitura, Instrumentos e Exibir; Novo, Abrir,
  Salvar, Importar, Digitalizar (quando o aplicativo tem seus modelos), Gravar e Exportar à direita), o texto LilyPond colorido como no desktop e com aba deslizante (toque nela para ocultar ou mostrar o texto, arraste-a para o lado para alargá-lo ou estreitá-lo; a largura é mantida), e a
  partitura desenhada pelo próprio motor de notação do Euterpes em folhas A4 com margens de 2 cm: pinça para zoom, arraste
  para rolar, Ajustar, virar páginas e cursor que acompanha a reprodução. A partitura é clara
  independentemente do tema, como no desktop. O telefone não tem a aba Exibir: suas visualizações
  ficam no menu ⋮, em *Exibir*, dentro e fora de Editar.
- **Edição: ativar e depois aplicar, como no desktop** ([ADR 9](../../adr/009-read-and-edit.md)):
  um símbolo da faixa é ativado e permanece pressionado, uma linha sob a faixa informa o que está
  ativo, e cada toque numa nota o aplica; o mesmo símbolo outra vez, ou *Parar*, o desativa. Um
  valor de nota escreve onde você toca na pauta e muda a duração da nota tocada. Legato, reguladores e
  sinais de oitava usam dois toques, na primeira e na última nota, como as repetições usam na
  primeira e na última nota de seus compassos. A aba Escrever inclui Mover, ferramentas de
  compasso, valores, pausas, acidentes e a área de transferência (com Excluir, uma tecla no
  desktop). No desktop, valores, pausas e acidentes ficam na aba Notas, separada. A aba Marcas
  contém articulações, ornamentos, dinâmicas, palavras, repetições e pedal; a aba Partitura, claves,
  tonalidades (*Outra tonalidade…* lista todas as trinta) e fórmulas de compasso. Pressionar um símbolo por
  mais tempo mostra seu nome. No telefone, cada aba mostra uma seção por vez, nomeada numa linha
  abaixo dela, e Editar abre nos valores de nota.
- **Mirar uma nota:** com um valor de nota ativo, um toque escreve na linha ou no espaço mais
  próximo. Se, em vez disso, você mantiver o dedo na pauta, a nota mostra onde será escrita, com seu
  nome acima do dedo, e soa a cada nova altura; mova o dedo para mirar (a nota sobe e desce à metade
  da velocidade dele) e levante-o para escrever. Fora da pauta, nada é escrito.
- **Palavras:** *Letra* ou *Acorde* ativa a ferramenta; tocar numa nota abre uma caixa sob ela, como
  no desktop, e desativa a ferramenta. Na letra, Espaço vai para a próxima nota e um hífen liga a
  sílaba à seguinte; Concluir ou ✓ no teclado escreve e fecha, ‹ e › voltam e avançam (Shift+Tab e
  Tab num teclado conectado), e ✕ fecha sem escrever. No telefone, as barras ficam ocultas enquanto
  a caixa está aberta.
- **Texto, emoji e andamento, como o desktop pede:** *Texto* pede as palavras acima de uma nota,
  com um ☺ ao lado da caixa que abre a grade de símbolos e emoji do desktop (sinais musicais,
  setas, matemática, pontuação, letras acentuadas, emoji): um toque escreve um onde está o
  cursor. O ☺ da paleta abre a grade nos emoji, e o tocado vai acima da nota. *Andamento* pede
  uma palavra, escolhida de Grave a Presto ou escrita, e as semínimas por minuto, ambas
  opcionais; escolher uma palavra sugere sua velocidade habitual.
- **Anotações**, na seção *Anotações* da aba Escrever: *À mão livre* com a *Caneta* (cor,
  espessura, opacidade), *Bloco de texto*, *Bloco LaTeX* e *Mover anotações*. O telefone não tem
  TeX, então desenha ele mesmo o bloco LaTeX: as fórmulas como MathML na visualização web do
  telefone e as palavras com os comandos de texto comuns, guardado como uma imagem do
  tamanho que o bloco tem no desktop; o que ele não consegue desenhar é indicado na janela do bloco (veja
  [Escrever música](writing.md#anotacoes)).
- **Selecionar notas:** sem ferramenta ativa, um toque seleciona a nota. Pressione e solte para
  acrescentar uma à seleção; pressione, segure e arraste para desenhar uma caixa (com uma
  ferramenta ativa, a caixa a aplica a todas as notas dentro). Somente Recortar, Copiar, Colar,
  Excluir e Duplicar atuam sobre a seleção, como os comandos de seleção do desktop: eles nunca são
  ativados. A seção *Seleção* da aba Escrever, como as teclas do desktop, seleciona todas as notas e
  move as notas selecionadas um grau ou uma oitava para cima ou para baixo.
- **Mover:** a mão da aba Escrever ativa o movimento, e um dedo sobre a nota a arrasta para cima ou
  para baixo para mudar a altura (indicada durante o movimento), para o lado até outro tempo da
  própria voz, ou até a outra pauta de um piano. Uma nota da seleção leva toda a seleção. Arrastar
  em outro lugar ainda move a página.
- **Compassos:** *Esta pauta* ou *Todas as pautas* ativa e as barras de compasso mostram sinais ⊕:
  toque em um para acrescentar um compasso ali, toque num compasso para escolhê-lo (fica colorido;
  pressione e segure para incluir até outro) e arraste um compasso lateralmente até outro para
  movê-lo. O menu *Ações de compasso* insere, duplica, exclui, esvazia ou move os compassos
  escolhidos.
- As ferramentas são as do desktop (`euterpes/core/editing/`). Desfazer e Refazer ficam no alto em
  qualquer aba, e desfazem também as anotações (desenhadas, escritas, movidas ou removidas), na
  ordem em que cada coisa foi feita. O painel de texto também é editável: a partitura acompanha
  depois de uma pausa na digitação. Seus erros (sobre vermelho) e avisos (sobre âmbar) são
  marcados como o desktop os marca, e o botão de aviso da barra inferior, com o número deles,
  mostra o próximo: selecionado no texto e explicado numa janela com sua linha; *Próximo problema*
  passa ao seguinte. O texto e a partitura seguem o cursor um do outro, como no desktop: uma
  nota tocada na partitura é selecionada no texto, e o cursor posto numa nota do texto a escolhe
  na partitura e a mostra.
- **Instrumentos**, a aba que assumiu a página Composição, como no desktop. *Instrumentos…* abre a
  janela do desktop: adicione uma pauta de um dos instrumentos; escolha uma pauta para subir ou
  descer, renomear, remover ou extrair como parte própria; e diga quem a toca, o que verifica sua
  extensão (uma nota fora da extensão, tocada na lista, é selecionada e trazida à vista) antes que
  *Usar nesta pauta* lhe dê o nome, o som, a clave e a transposição do instrumento. *Títulos* edita
  dedicatória, título, subtítulo, compositor e opus numa única etapa de Desfazer. *Transpor* desloca
  por um intervalo para cima ou para baixo, ou para uma tonalidade pelo caminho mais curto, as notas
  selecionadas ou a partitura inteira.
- **Três maneiras de mostrar a partitura**, como no desktop, na aba Exibir (no telefone,
  ⋮ ▸ *Exibir*): *Páginas* (folhas do papel escolhido), *Rolagem* (uma faixa contínua, com linhas
  da largura da visualização no zoom
  atual e reorganizadas ao alterar o zoom) e *Acompanhar* (uma linha sem títulos, que desliza por um
  cursor parado a um quinto do início, mantendo claves, tonalidade e compasso à esquerda sobre os
  compassos que passam). *Velocidade constante*, na barra inferior, distribui as notas pelo tempo
  para que o cursor se mova sempre à mesma velocidade, nas três opções. A escolha é lembrada. Em *Páginas*, *Duas páginas* mostra as folhas de duas em
  duas, como um livro aberto, e *Horizontal*, no tablet, vira as folhas para o formato paisagem, como
  no desktop. A música à vista continua à vista quando muda o modo de mostrá-la ou a tela gira.
- **Editar ou ler:** *Editar* (ao lado de Desfazer) alterna entre editar e ler a partitura. Fora de
  Editar, um dedo move a música em qualquer direção e a deixa deslizar, dois dedos fazem pinça, um toque
  duplo amplia ou volta à largura da folha, e nada fica selecionado ou ativado. No telefone, a faixa
  mostra as abas apenas em Editar. O *Voltar* do Android sai um passo por vez: de outra página para
  Escrever, depois da ferramenta ativa, do texto e de Editar, e só então do aplicativo.
- **Novo e Salvar**, como no desktop: Novo começa com a melodia curta do desktop; peça incluída abre
  como cópia, então o primeiro Salvar pede título e a guarda como própria do usuário em
  *Minhas partituras* na biblioteca (com as imagens); salvamentos posteriores escrevem ali. Uma
  estrela antes do título marca alterações não salvas, e Novo ou abrir peça pergunta antes se devem
  ser salvas. Uma partitura gravada, digitalizada ou importada já começa como não salva.
- **O trabalho não salvo permanece.** O Android pode fechar um aplicativo em segundo plano, ou
  recriar a janela dele, a qualquer momento. Enquanto isso, uma partitura com alterações não salvas
  fica guardada no armazenamento privado do aplicativo, fora dos backups, e volta com o texto, as
  anotações e o local onde Salvar escreve. O histórico de Desfazer, o andamento, o solo e a
  repetição não são restaurados.
- **Exportar**, com a lista do desktop; cada opção pergunta onde pelo seletor Android: PDF no papel escolhido, com números de página, cabeçalho e rodapé; uma imagem PNG, JPEG ou SVG alta (o SVG traz glifos
  musicais em contorno e imagens incorporadas, sem depender de fonte); MIDI, WAV (o soundfont
  escolhido, ou o som embutido: o sintetizador aditivo do desktop, levado ao Kotlin em
  `Rendering.kt`), MP3 (o mesmo som a 192 kbit/s pelo LAME:
  `lameenc`, cuja versão o índice de pacotes do Chaquopy compilou para Android), MusicXML e cópia do
  texto LilyPond.
- **Gravar**, como no desktop: toque uma peça e o Euterpes a escreve como uma nova partitura, ainda
  não salva. Escolha com o que tocar (as teclas na tela, um teclado MIDI ou o microfone, que ouve uma
  nota de cada vez), o andamento em semínimas por minuto, a fórmula de compasso, o valor de nota para
  arredondar o ritmo e se o metrônomo deve marcar, com até quatro compassos de contagem; pressione
  *Iniciar*, toque após a contagem e depois *Parar e montar a partitura*. As notas são escritas como
  o desktop as escreve, pelo próprio gravador e pela própria notação dele
  (`euterpes/mobile_recording.py`): acordes, as duas mãos em duas pautas, ligaduras nas divisões de
  compasso, pausas e a armadura deduzida das notas. O piano da janela pode ser tocado qualquer que
  seja a entrada, com duas oitavas no telefone. Cada nota é medida pelos cliques tal como o
  alto-falante os tocou, menos o atraso da entrada que *Calibrar* mede na Prática. O microfone é
  analisado e nunca gravado, as notas tocadas ficam somente na memória, e uma tomada para depois de
  vinte minutos.
- **Digitalizar**, ao lado de Importar (no menu ⋮ no telefone): o aplicativo de câmera fotografa
  uma página, e o homr lê a música dela no telefone, como o desktop lê uma digitalização, em um
  minuto ou alguns (uma barra mostra o progresso, e Cancelar interrompe a leitura). A partitura abre
  como uma nova, ainda não salva. Importar e *Adicionar uma peça…* leem do mesmo modo uma imagem PNG
  ou JPEG, e uma foto compartilhada com o Euterpes a partir da galeria também abre assim. Um PDF
  também é lido, escolhido ou compartilhado: o Android desenha suas páginas, e o homr as lê uma após
  a outra numa só partitura, portanto dez páginas levam dez vezes mais tempo; enquanto isso, a tela
  permanece acesa. O desktop lê um PDF feito por um programa de música a partir dos sinais que o
  arquivo contém, mais depressa e com menos erros; o telefone lê todo PDF como uma digitalização. O
  telefone lê numa imagem o mesmo que o desktop, com os mesmos leitores (homr e RapidOCR): as notas,
  as marcas, o pedal e as palavras (título, compositor, *dolce*, nomes de acordes).
  Nada sai do telefone: a imagem é
  apagada assim que lida, e o próprio aplicativo nunca abre a câmera, por isso não pede nenhuma
  permissão. Os modelos do homr e os do leitor de texto vêm com o aplicativo pelo Google Play, num
  pacote de recursos; cada digitalização os copia para o armazenamento do aplicativo (cerca
  de 205 MB) e remove as cópias ao terminar, e a memória deles também é devolvida.
- **Biblioteca**, como no desktop: campo de busca (título, compositor, número ou pasta), árvore de
  pastas, detalhes da peça escolhida com *Abrir esta peça* e suas páginas (até doze, obtidas do
  PDF ou geradas pelo núcleo na ausência dele). Um toque longo cria, renomeia, move (*Mover para…*,
  em vez de arrastar) ou remove categorias e peças; remover uma peça exclui seus arquivos, pois o
  Android não tem lixeira. *Adicionar uma peça…* lê um arquivo LilyPond, MusicXML, MEI, ABC, MIDI ou
  LaTeX, uma gravação ou (quando o aplicativo tem seus modelos) um PDF ou uma imagem PNG ou
  JPEG de uma página, e pede seus detalhes. A biblioteca fica no armazenamento do aplicativo: não é possível escolher sua
  pasta. No telefone, os detalhes aparecem sob a árvore e as páginas ocupam a tela inteira
  (*Prévia*).
- **Praticar**, como no desktop: marque sua parte; *Esperar por mim* ou *Manter o andamento*; ouça
  também sua parte, faça soar as notas tocadas e aceite qualquer oitava; repita compassos,
  começando mais devagar e acelerando; Iniciar, Parar e Recomeçar (o Tocar da barra faz o
  mesmo); notas avaliadas recebem cor na partitura, e as esperadas, a cor de destaque; resultado,
  última nota e *O que praticar em seguida*, mantidos no aparelho. Toca-se no piano da tela, com
  as 88 teclas de Lá0 a Dó8 (cinco oitavas visíveis no tablet, duas no telefone, com setas para
  percorrê-lo), com o andamento da barra inferior e a contagem do Metrônomo. O serviço de prática
  do desktop faz a avaliação (`euterpes/services/app_practice.py`) num reprodutor silencioso; o
  aplicativo faz soar as partes a serem ouvidas por meio de um arquivo MIDI sincronizado com ele. A entrada pode ser o teclado na tela, um teclado
  MIDI (USB ou Bluetooth, pelo serviço MIDI do Android) ou o microfone, uma voz; *Calibrar* mede o
  atraso da entrada ao tocar junto com os cliques. *Na partitura* mostra as notas tocadas como
  sombra, faz a nota no cursor pulsar e desenha durações como barras; Opções guarda os efeitos ao acertar
  uma nota (tremor, halo, brilho, faíscas, estrelas, corações, fogos de artifício), sua paleta e a
  aparência do cursor (barra, ponto, ponto saltitante, emoji), como no desktop. *Gravar esta
  rodada* guarda a rodada no aparelho, incluindo o som do microfone quando ele for a entrada;
  *Gravações…* reproduz a rodada na partitura, lista erros, renomeia, exclui e exporta o som em WAV
  ou MP3. Não há exportação em vídeo.
- **Ritmo** e **Leitura à primeira vista**, abas no alto da página Praticar, como os jogos do
  desktop: alguns compassos nunca vistos, num nível (1 a 6), com o número de compassos, o andamento,
  a clave na leitura à primeira vista e *Clique em cada tempo*; *Escutar* os toca depois de um
  compasso de cliques, *Novo ritmo* ou *Novos compassos* cria outros, e *Iniciar* toca um compasso
  de cliques e depois avalia cada nota à medida que ela chega. O ritmo é tocado na área *Bater* (ou
  em qualquer tecla da entrada: a altura nunca conta), segurando cada nota por toda a sua duração;
  na leitura à primeira vista, os compassos são tocados uma vez, no tempo e na altura escrita, no
  piano da tela ou na entrada. Depois vêm o resultado, a contagem de cada tipo e as cores na pauta.
  Os compassos são um documento à parte: a peça aberta nunca é alterada, e as rodadas de um jogo
  não são lembradas para *O que praticar em seguida* nem gravadas. Os textos dos jogos são os do
  desktop, nas suas traduções.
- **Ditado**, a terceira aba, como o do desktop: uma melodia curta nunca ouvida, num nível (1 a 6),
  com o número de compassos, a clave e *Dar a primeira nota*. *Tocar* a toca depois de um compasso
  de contagem, quantas vezes você quiser, e *Nova melodia* cria outra. A resposta é escrita numa
  pauta vazia, própria da aba, com as ferramentas do ditado do desktop (valores de nota, o ponto e
  a ligadura de prolongamento, pausas, acidentes, articulações e dinâmicas), escolhidas e tocadas
  na pauta como na página Escrever; as notas escolhidas sobem ou descem um grau ou uma oitava, ou
  viram pausas com *Excluir*. Nada soa quando uma nota é escrita. Desfazer, Refazer e *Limpar*
  agem só na resposta. *Conferir* a pontua nas seis partes do desktop, com a soma sobre 100 (tocar
  numa parte diz o que ela avalia), e mostra a melodia sob a resposta, com as notas em verde onde a
  resposta as tem na altura e no momento certos e em vermelho onde não; depois, *Tocar a sua* toca
  a resposta. Um telefone deixa as ferramentas em seções sob a resposta, e o nível, os compassos,
  a clave e a primeira nota em *Opções*; um tablet as põe em barras acima. A peça aberta nunca é
  alterada.
- **Ferramentas:** Afinador e Metrônomo na mesma página da barra lateral. Deslize para a esquerda a
  partir do Afinador para chegar ao Metrônomo, para a direita para voltar, ou toque em seus nomes no
  título, que marca o mostrado. A haste do pêndulo e a roda do afinador aceitam arrastos que
  comecem neles.
- **Metrônomo**, como no desktop: arraste a haste do pêndulo para definir o andamento (silencioso
  enquanto segurada, batendo de onde for solta), toque nela para parar; 30 a 250 batidas por minuto,
  tempos por compasso, acento, *Bater* para marcar o andamento e contagem de até quatro compassos
  antes da partitura. É o único metrônomo da barra inferior: enquanto a partitura toca, ele bate conforme os
  tempos dela (blocos de madeira escritos no MIDI reproduzido); fora disso, marca por conta própria.
- **Afinador**, como no desktop: a roda de notas, girada por arrasto, toque ao lado do visor ou
  botões de passo, com a agulha de cents dentro e *Escutar* no centro; *Definir como nota-alvo*; Lá4
  de 400 a 480 Hz; tom de referência, contínuo ou tocado uma vez, para cada corda de instrumento ou
  qualquer nota; e gráfico e resumo da sessão. O rastreador de altura YIN
  (`euterpes/dsp/pitch.py`, em Kotlin em `Listening.kt`) ouve de 40 a 4300 Hz; o núcleo mantém a
  sessão. Sair do afinador para a escuta e o tom. O Android pede acesso ao microfone na primeira
  vez; nada do que for ouvido fica guardado.
- **Silêncio global do microfone** na barra inferior, como no desktop: quando ativo, nada ouve.
- **Opções**, nas páginas do desktop. *Geral*: nomes das notas (letras, letras alemãs ou solfejo), abrir na
  última peça (ligado, a menos que você o desligue), cópia da partitura mantida nos arquivos
  exportados (não no PDF), aviso do que um
  formato não pode guardar, Doar e o menu Ajuda do desktop (*Documentação*, *Relatar um problema…*,
  ambos no navegador). *Aparência*: temas, destaque, cores próprias para texto e seleção, tema da
  partitura, tamanho do texto e quebras de linha do editor. *Visão da partitura*: papel,
  orientação, margens, tamanho da partitura impressa e espaçamento (folhas do tablet e PDF; no
  telefone, a música se distribui pela largura) e notas coloridas para leitura. *Prática*: modo da
  rodada, entrada e opções, repetição lenta, atraso de entrada, efeitos e cursor. *Som*: silêncio,
  mudo do microfone, contagem,
  altura do Lá4, soundfonts e atraso da imagem em relação ao som (0 a 500 ms, ajustado de ouvido
  com o metrônomo). Idioma, pasta da biblioteca, verificação de atualizações, programa LaTeX, escolha
  de microfone e a página Acessibilidade do desktop não estão aqui.
- **Tamanho da partitura impressa** é uma porcentagem do tamanho de pauta que o arquivo define (`set-global-staff-size`) ou, sem isso, do tamanho físico automático, separado do zoom da tela. Um valor maior pode precisar de mais páginas de PDF; um sistema alto demais para uma folha é reduzido para caber. No telefone, a folha na tela é mais estreita que o papel escolhido para o PDF.
- **O papel do próprio arquivo** vale mais: a folha e as margens do seu `\paper` substituem as das Opções, nas folhas do tablet e no PDF.
- Os nomes dos instrumentos seguem o arquivo, como o LilyPond os imprime: o `instrumentName` de uma pauta antes da primeira linha, seu `shortInstrumentName` antes das seguintes e nada quando ela não tem. **Repetir o nome completo dos instrumentos quando não houver nome curto**, desligado no início, põe o nome completo antes de cada linha de uma pauta sem nome curto.
- **Decoração das páginas**, em *Opções ▸ Visão da partitura* e na aba Partitura da página Escrever, vale para a exibição de páginas e a exportação PDF: posição do número da página ou nenhum, se a primeira página é numerada e o primeiro número. Os modelos de cabeçalho e rodapé aceitam `{title}`, `{composer}`, `{page}` e `{pages}`; o cabeçalho começa na segunda página.
- **Jornada de Orfeu**, a aventura do desktop, oferecida uma vez no primeiro início e mantida em
  *Opções ▸ Geral* (retomar, recomeçar). A história, a ordem dos onze capítulos e a solução de
  cada um pertencem ao núcleo (`euterpes/core/quest.py`), compartilhado com o desktop; o aplicativo
  adapta cada tarefa ao toque, destaca o controle a usar e observa quando ela é concluída. No
  telefone, o cartão é recolhido até a tarefa assim que você passa por ele.
- **Exibições do pulso**, como no desktop: além do pêndulo, uma barra de tempos, bola oscilante,
  círculo e polígono (Metrônomo, *Visualização*); um toque nelas inicia e para o metrônomo.
- **O metrônomo atrás da partitura**, como no desktop: *Mostrar atrás da partitura* na página Metrônomo, com seu tamanho. Ele aparece pálido atrás das notas, na visualização escolhida ali, enquanto o metrônomo bate. O papel, o metrônomo e as notas são três camadas, então um quadro da oscilação não redesenha nenhuma das outras duas.
- **O ícone** é adaptável, feito a partir do desenho do desktop (`tools/lyre.svg`) por
  `tools/make_icon.py`: o iniciador aplica sua máscara, e ícones temáticos tingem a lira.
- **Telefones** (um único aplicativo assume o layout de telefone em tela com
  largura menor que 600 dp ou altura menor que 480 dp, alternando ao girar tablet ou desdobrar
  telefone): Escrever, Praticar, Ferramentas, Biblioteca e Opções (≡) na parte inferior, com
  atalhos para Afinador e Metrônomo na barra de controles; barra superior fina com nome da página
  (título da partitura em Escrever, com Editar, Desfazer, Refazer, texto e comandos de arquivo; em
  Ferramentas, os dois nomes para alternar); abas da faixa ao pé de Escrever, cada uma abrindo uma
  linha com suas seções (Marcas: Articulações, Ornamentos, Dinâmicas e assim por diante) e acima dela
  os símbolos da seção escolhida, com a partitura ainda visível para tocar nas notas; texto no
  lugar da partitura; partitura gerada em papel de 100 mm de largura, para a
  pauta manter tamanho legível e a música fluir pela tela. Tocar, parar, posição, Afinador,
  Metrônomo, andamento (seu menu contém a chave do metrônomo), microfone e som permanecem visíveis. A
  Biblioteca põe os detalhes sob a árvore; os controles do Metrônomo quebram linha, e os cartões do
  Afinador rolam.
- **Um telefone deitado** tem as páginas ao longo do lado esquerdo, o título e os controles de
  reprodução numa só barra e as ferramentas ao lado da música, em vez de abaixo dela: a faixa em
  Editar, as escolhas de Praticar e de seus jogos, os controles do Metrônomo ao lado da imagem dele, o
  tom e o gráfico do Afinador ao lado da roda, os detalhes de uma peça ao lado da árvore da Biblioteca. A
  partitura é disposta para a tela larga.

Ainda não estão no Android: na Prática, escolher compassos de repetição na partitura e
exportar uma gravação em vídeo; as exportações FLAC e Ogg Vorbis; e o tom do afinador num soundfont
(é o simples). A sombra da nota que o desktop mostra quando o mouse passa aparece aqui enquanto um
dedo é mantido na pauta.

## Compilar

O projeto Gradle fica em `android/`.

- Instale o Android SDK (API 36 e build-tools 36.0.0), o NDK 30.0.16248370, o JDK 17 ou mais
  novo, o Python 3.13, o Bash e o GNU make. Primeiro, gere os wheels locais do LAME a partir da raiz
  do repositório (troque o caminho do NDK):
  `python android/build_lame_wheels.py --ndk "$ANDROID_HOME/ndk/30.0.16248370"`.
  No Windows, use o Git Bash e o GNU make, e passe os caminhos dos executáveis com `--bash`,
  `--shell` e `--make` se não estiverem no PATH. O caminho do shell precisa ter um caminho curto sem
  espaços. Depois abra `android/` no Android Studio ou execute `gradlew assembleDebug` ali.
- A versão do aplicativo é a do programa, lida em `euterpes/__init__.py`.
- O Chaquopy instala o `lameenc` e a biblioteca LAME recompilada somente de
  `android/build/lame-wheels`; ele não pode recorrer em silêncio à antiga biblioteca alinhada a 4 KB
  do índice de pacotes. O gerador de wheels verifica os hashes fixados da fonte e do wheel original,
  usa o NDK para ligar o LAME com alinhamento de 16 KB e remove o antigo executável de linha de
  comando, que não é usado. Esses wheels são privados deste aplicativo: a biblioteca recompilada
  visa a API 26, embora a etiqueta herdada do wheel diga API 21; a compilação do Gradle exige API 26
  ou superior. O gerador precisa de acesso à rede para obter suas entradas fixadas. O Chaquopy
  precisa do Python 3.13 no computador, igual ao do aplicativo. Se o `python` padrão for outro,
  defina `euterpes.buildPython=<path to a python>` em `android/local.properties`.
- Os wheels da digitalização com a câmera (numpy e Pillow, com as bibliotecas que eles ligam) vêm
  do índice de pacotes do Chaquopy, fixados por hash e verificados quanto ao alinhamento de 16 KB:
  `python android/fetch_wheels.py`, uma vez, antes da primeira compilação.
- Os seis modelos do homr e os três do leitor de texto vão num pacote de recursos de instalação
  (`android/models`), que o Google Play instala com o app: `python tools/fetch_engines.py` os coloca em
  `engines/homr`, e a compilação os liga ao pacote (links físicos, ou cópias onde o disco
  não permite links). Um APK não leva pacotes de recursos, então um APK de `assembleDebug` tem os
  modelos entre seus próprios recursos, e Digitalizar funciona em qualquer dispositivo ou emulador
  em que for instalado.
- Outras configurações de `android/local.properties`: `euterpes.buildRoot=<folder>` compila cada
  módulo ali (`<folder>/app`) em vez de no repositório, para um disco com mais espaço;
  `euterpes.x86=true` acrescenta x86_64 para o emulador, e `euterpes.x86=only` compila só x86_64,
  um APK de emulador com metade do tamanho. Nenhum lançamento tem x86_64.
- A fonte da biblioteca do LAME 3.100 é LGPL versão 2 ou posterior; o wheel `lameenc` 1.7.0 declara
  LGPL versão 3. Os arquivos de licença deles permanecem nos requisitos empacotados. O gerador usa o
  [arquivo de fonte do LAME](https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz)
  sem modificações e o [wheel do codificador do Chaquopy](https://chaquo.com/pypi-13.1/lameenc/),
  baseado no [lameenc 1.7.0](https://github.com/chrisstaite/lameenc/tree/v1.7.0) com o
  [patch de compilação do Chaquopy](https://github.com/chaquo/chaquopy/blob/0438424bfc4cb582e4b214bbabfcd4bdf1152bb5/server/pypi/packages/lameenc/patches/chaquopy.patch).
  O wheel da ligação inclui o texto da LGPLv3, mas não o texto da GPLv3 que ela incorpora. Quem
  distribui precisa avaliar os textos GPL/LGPL aplicáveis e os requisitos de fonte, aviso,
  substituição e instalação; manter apenas os arquivos de licença do wheel não garante a
  conformidade.
- A fonte, os hashes dos wheels de entrada, a revisão do NDK e as opções de compilação são fixados.
  Os carimbos de data dos arquivos do wheel recompilado são fixos; bytes idênticos em máquinas ou
  conjuntos de ferramentas diferentes não são garantidos.
- Depois de compilar, execute `python android/verify_16k.py android/app/build/outputs/apk/debug/app-debug.apk`
  (sob a raiz de compilação, se houver uma) e o mesmo comando com `android/app/build/outputs/bundle/release/app-release.aab` depois de
  `bundleRelease`. Eles conferem os segmentos de carga ELF, inclusive os arquivos aninhados do
  Chaquopy, não o alinhamento do ZIP. Confira o APK à parte com o `zipalign -c -P 16 4 <apk>` do SDK.
  Um pacote de lançamento também exige assinatura, a verificação de alinhamento dos APKs gerados pela
  Play e testes num dispositivo ou emulador Android com páginas de 16 KB antes da publicação.
- A compilação copia o pacote `euterpes` do repositório para o aplicativo, sem `ui/`, adaptadores do
  desktop e linha de comando, além da fonte Bravura e do ícone como recursos Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` instala num dispositivo ou
  emulador. Para experimentar o layout de tablet num emulador de telefone:
  `adb shell wm size 2560x1600` e `adb shell wm density 320` (desfaça com `wm size reset` e
  `wm density reset`, que volta ao layout de telefone enquanto o aplicativo roda).
- As compilações de depuração trazem uma autoverificação (`app/src/debug`), que nunca vai num
  lançamento. Ela roda sobre arquivos postos na pasta do aplicativo com
  `adb exec-in run-as io.github.dutrairs.euterpes sh -c 'cat > files/NAME' < FILE`, e é iniciada
  com `adb shell am start -n io.github.dutrairs.euterpes/.SelfCheckActivity`; o relatório fica em
  `adb logcat -s EuterpesCheck` e em `files/selfcheck.txt`.
  - `cv2_cases.json`, feito com `python android/make_cv2_cases.py cv2_cases.json`: as chamadas
    de OpenCV que o homr faz, executadas de novo com o `cv2` do aplicativo
    (`app/src/main/python/cv2`) e comparadas com o OpenCV do desktop.
  - `scan.png` com os seis modelos em `files/models/` (ou a cópia que a primeira digitalização do
    aplicativo fez): a página lida como o aplicativo lê uma fotografia; o resultado é escrito em
    `files/scan-read.json`, e o relatório dá a memória do aplicativo antes e depois da página e
    qualquer sessão de modelo ainda carregada.
  - `bench/<piece>/page<n>.png`, as páginas de uma peça do conjunto de teste de precisão, com os
    modelos: as páginas de cada pasta lidas numa só execução; o `read.musicxml` dela fica ao lado,
    para ser avaliado no computador com `tools/accuracy`, e o relatório dá o tempo e a memória
    antes, no máximo e depois. Dê a cada página uma pasta própria: o aplicativo lê uma página por
    vez, e duas páginas numa só execução excederam um emulador de 2,5 GB.

## Onde fica o código

| Parte | Local |
|---|---|
| Fachada chamada pelo Kotlin (biblioteca, desenho da partitura, MIDI, metrônomo, afinador) | `euterpes/mobile.py` |
| Layout de página compartilhado com a visualização em páginas do desktop | `euterpes/core/engraving/pages.py` |
| Caminhos do Android (`IS_ANDROID`, pasta privada do aplicativo) | `euterpes/paths.py` |
| A janela: barra lateral, barra inferior, Opções; escolha do layout | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| Janela do telefone: barra superior, páginas ao pé, controles | `Phone.kt` |
| Páginas | `WritePage.kt`, `LibraryPage.kt`, `ToolsPage.kt` |
| As janelas da partitura: Instrumentos, Títulos, Transpor | `ScoreDialogs.kt` |
| Biblioteca | `LibraryDialogs.kt`, `LibraryPreview.kt` |
| Prática | `PracticePage.kt`, `Practice.kt`, `Piano.kt`, `MidiKeys.kt`; `euterpes/services/app_practice.py` |
| Ritmo e Leitura à primeira vista | `GamesPage.kt`, `Games.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Ditado | `DictationPage.kt`, `Dictation.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Gravar | `Recorder.kt`, `RecordDialog.kt`; `euterpes/mobile_recording.py` |
| Digitalizar: os modelos, a janela de espera; o homr no processo do aplicativo; seu `cv2` e `onnxruntime` | `Scan.kt`; `euterpes/mobile_scan.py`; `android/app/src/main/python/`; o pacote dos modelos em `android/models/` |
| Ferramentas | `MetronomePage.kt`, `BeatViews.kt`; `TunerPage.kt`, `TunerDial.kt`, `TunerChart.kt` |
| Desenho da partitura e cursor | `ScoreView.kt`, `Engraving.kt` |
| Estado e chamadas a Python | `AppState.kt`, `Python.kt` |
| Som: reprodução, cliques, tom | `Player.kt`, `Sound.kt` |
| Soundfonts: os arquivos, os downloads, o som gerado | `SoundFonts.kt`, `euterpes/mobile_sound.py` |
| Audição: microfone e rastreador de altura YIN | `Listening.kt` (testes em `app/src/test/`) |
| Exportar: desenho PDF e PNG, contornos de glifos para SVG; renderização WAV | `Exports.kt`, `Rendering.kt` |
| Escritor de SVG (núcleo compartilhado) | `euterpes/core/engraving/svg.py` |
| A aventura: história e regras; textos para toque; cartão | `euterpes/core/quest.py`; `mobile.py`; `Quest.kt`, `QuestCard.kt` |
| Cores e componentes copiados do desktop | `Theme.kt`, `Widgets.kt` |
| Testes da fachada | `tests/test_mobile*.py` |
