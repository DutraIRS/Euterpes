# Euterpes no Android

O Euterpes funciona em tablets e telefones Android por meio do **Chaquopy**, que incorpora Python em
um aplicativo Android comum: telas nativas em Kotlin e Jetpack Compose, organizadas como no desktop,
acionam pelo mesmo núcleo Python por meio da fachada sem Qt
[`euterpes.mobile`](../../../euterpes/mobile.py). Motivo: [ADR 7](../../adr/007-android-with-chaquopy.md).

## Estado (alfa; tablets primeiro, telefones iniciados)

Verificado num emulador de tablet (1280 × 800 dp, paisagem), nos temas claro e escuro, em 23 de
novembro de 2026:

- **A janela**, como no desktop: trilho de páginas (Doar e Opções no fim), página e barra inferior
  (reproduzir, parar, andamento de 25 a 200%, metrônomo, compasso e tempo, som).
- **Escrever:** a faixa (abas Escrever, Sinais, Partitura, Instrumentos e Exibir; Novo, Abrir,
  Salvar, Importar, Gravar e Exportar à direita), o texto LilyPond colorido como no desktop e com aba deslizante, e a
  partitura gravada pelo próprio gravador em folhas A4 com margens de 2 cm: pinça para zoom, arraste
  para rolar, Ajustar, virar páginas e cursor que acompanha a reprodução. A partitura é clara
  independentemente do tema, como no desktop.
- **Edição: ativar e depois aplicar, como no desktop** ([ADR 9](../../adr/009-read-and-edit.md)):
  um símbolo da faixa é ativado e permanece pressionado, uma linha sob a faixa informa o que está
  ativo, e cada toque numa nota o aplica; o mesmo símbolo outra vez, ou *Parar*, o desativa. Um
  valor de nota escreve onde você toca na pauta e muda a duração da nota tocada. Legato, hairpins e
  sinais de oitava usam dois toques, na primeira e na última nota, como as repetições usam na
  primeira e na última nota de seus compassos. A aba Escrever inclui Mover, ferramentas de
  compasso, valores, pausas, acidentes e a área de transferência (com Excluir, uma tecla no
  desktop). No desktop, valores, pausas e acidentes ficam na aba Notas, separada. A aba Sinais
  contém articulações, ornamentos, dinâmicas, palavras, repetições e pedal; a aba Partitura, claves,
  tonalidades (*Outra tonalidade…* lista todas as trinta) e compassos. Pressionar um símbolo por
  mais tempo mostra seu nome. No telefone, cada aba mostra uma seção por vez, nomeada numa linha
  abaixo dela.
- **Palavras:** *Letra* ou *Acorde* ativa a ferramenta; tocar numa nota abre uma caixa sob ela, como
  no desktop, e desativa a ferramenta. Na letra, Espaço vai para a próxima nota e um hífen liga a
  sílaba à seguinte; Concluir ou ✓ no teclado escreve e fecha, ‹ e › voltam e avançam (Shift+Tab e
  Tab num teclado conectado), e ✕ fecha sem escrever. No telefone, as barras ficam ocultas enquanto
  a caixa está aberta.
- **Selecionar notas:** sem ferramenta ativa, um toque seleciona a nota. Pressione e solte para
  acrescentar uma à seleção; pressione, segure e arraste para desenhar uma caixa (com uma
  ferramenta ativa, a caixa a aplica a todas as notas dentro). Somente Recortar, Copiar, Colar,
  Excluir e Duplicar atuam sobre a seleção, como os comandos de seleção do desktop: eles nunca são
  ativados.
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
  qualquer aba. O painel de texto também é editável: a partitura acompanha depois de uma pausa na
  digitação.
- **Instrumentos**, a aba que assumiu a página Composição, como no desktop: adicione uma pauta de um
  dos instrumentos ou atribua outro a uma pauta (nome, som, clave e transposição). Extrair parte e
  Transpor aparecem, mas ainda não podem ser usados.
- **Três maneiras de mostrar a partitura**, como no desktop, na aba Exibir: *Páginas* (folhas do
  papel escolhido), *Rolar* (uma faixa contínua, com linhas da largura da visualização no zoom
  atual e reorganizadas ao alterar o zoom) e *Acompanhar* (uma linha sem títulos, que desliza por um
  cursor parado a um quinto do início, mantendo claves, tonalidade e compasso à esquerda sobre os
  compassos que passam). *Velocidade constante*, na barra inferior, distribui as notas pelo tempo
  para que o cursor se mova sempre à mesma velocidade, nas três opções. A escolha é lembrada.
- **Editar ou ler:** *Editar* (ao lado de Desfazer) alterna entre editar e ler a partitura. Fora de
  Editar, um dedo move a música em qualquer direção e a deixa deslizar, dois dedos ampliam, um toque
  duplo amplia ou volta à largura da folha, e nada fica selecionado ou ativado. No telefone, a faixa
  mostra as abas apenas em Editar.
- **Novo e Salvar**, como no desktop: Novo começa com a melodia curta do desktop; peça incluída abre
  como cópia, então o primeiro Salvar pede título e a guarda como própria do usuário em
  *Minhas partituras* na biblioteca (com as imagens); salvamentos posteriores escrevem ali. Uma
  estrela antes do título marca alterações não salvas, e Novo ou abrir peça pergunta antes se devem
  ser salvas.
- **Exportar**, com a lista do desktop; cada opção pergunta onde pelo seletor Android: PDF no papel escolhido, com números de página, cabeçalho e rodapé; uma imagem PNG ou SVG alta (o SVG traz glifos
  musicais em contorno e imagens incorporadas, sem depender de fonte); MIDI, WAV (sintetizador aditivo
  do desktop, levado ao Kotlin em `Rendering.kt`), MP3 (o mesmo som a 192 kbit/s pelo LAME:
  `lameenc`, cuja versão o índice de pacotes do Chaquopy compilou para Android), MusicXML e cópia do
  texto LilyPond.
- **Biblioteca**, como no desktop: campo de busca (título, compositor, número ou pasta), árvore de
  pastas, detalhes da peça escolhida com *Abrir esta peça* e suas páginas (até doze, obtidas do
  PDF ou gravadas pelo núcleo na ausência dele). Um toque longo cria, renomeia, move (*Mover para…*,
  em vez de arrastar) ou remove categorias e peças; remover uma peça exclui seus arquivos, pois o
  Android não tem lixeira. *Adicionar peça…* lê um arquivo LilyPond, MusicXML, MIDI ou LaTeX e pede
  seus detalhes. A biblioteca fica no armazenamento do aplicativo: não é possível escolher sua
  pasta. No telefone, os detalhes aparecem sob a árvore e as páginas ocupam a tela inteira
  (*Visualização*).
- **Praticar**, como no desktop: marque sua parte; *Espere por mim* ou *Manter o andamento*; ouça
  também sua parte, faça soar as notas tocadas e aceite qualquer oitava; repita compassos,
  começando mais devagar e acelerando; Iniciar, Parar e Recomeçar (o Reproduzir da barra faz o
  mesmo); notas avaliadas recebem cor na partitura, e as esperadas, a cor de destaque; resultado,
  última nota e *O que praticar depois*, mantidos no aparelho. Toca-se no piano da tela (cinco
  oitavas no tablet, duas com setas no telefone), com o andamento da barra inferior e a contagem
  inicial do metrônomo. O serviço de prática do desktop faz a avaliação
  (`euterpes/services/app_practice.py`) num reprodutor silencioso; o aplicativo soa as partes
  ouvidas por meio de um arquivo MIDI sincronizado. A entrada pode ser o teclado na tela, um teclado
  MIDI (USB ou Bluetooth, pelo serviço MIDI do Android) ou o microfone, uma voz; *Calibrar* mede o
  atraso da entrada ao tocar junto com os cliques. *Na partitura* mostra as notas tocadas como
  sombra, faz a nota atual pulsar e desenha durações como barras; Opções guarda os efeitos ao acertar
  uma nota (tremor, halo, brilho, faíscas, estrelas, corações, fogos de artifício), sua paleta e a
  aparência do cursor (barra, ponto, ponto saltitante, emoji), como no desktop. *Gravar esta
  sessão* a guarda no aparelho, incluindo o som do microfone quando ele for a entrada;
  *Gravações…* reproduz a sessão na partitura, lista erros, renomeia, exclui e exporta o som em WAV
  ou MP3. Não há exportação em vídeo.
- **Ferramentas:** Afinador e Metrônomo na mesma página do trilho. Deslize para a esquerda a partir
  do Afinador para chegar ao Metrônomo, para a direita para voltar, ou toque em seus nomes no
  título, que marca o mostrado. A haste do pêndulo e o seletor do afinador aceitam arrastos que
  comecem neles.
- **Metrônomo**, como no desktop: arraste a haste do pêndulo para definir o andamento (silencioso
  enquanto segurada, batendo de onde for solta), toque nela para parar; 30 a 250 batidas por minuto,
  tempos por compasso, acento, tap tempo e contagem inicial de até quatro compassos antes da
  partitura. É o único metrônomo da barra inferior: enquanto a partitura toca, ele bate conforme os
  tempos dela (blocos de madeira escritos no MIDI reproduzido); fora disso, marca por conta própria.
- **Afinador**, como no desktop: seletor de notas movido por arrasto, toque ao lado do visor ou
  botões de passo, com a agulha de cents dentro e *Ouvir* no centro; *Definir como nota-alvo*; Lá4
  de 400 a 480 Hz; tom de referência, contínuo ou tocado uma vez, para cada corda de instrumento ou
  qualquer nota; e gráfico e resumo da sessão. O rastreador YIN
  (`euterpes/dsp/pitch.py`, em Kotlin em `Listening.kt`) ouve de 40 a 4300 Hz; o núcleo mantém a
  sessão. Sair do afinador para a escuta e o tom. O Android pede acesso ao microfone na primeira
  vez; nada do que for ouvido fica guardado.
- **Silêncio global do microfone** na barra inferior, como no desktop: quando ativo, nada ouve.
- **Opções**, nas páginas do desktop. *Geral*: nomes das notas (letras ou solfejo), abrir na última
  peça, cópia da partitura mantida nos arquivos exportados (não no PDF), aviso do que um formato não
  pode guardar e Doar. *Aparência*: temas, destaque, cores próprias para texto e seleção, tema da
  partitura, tamanho do texto e quebras de linha do editor. *Exibição da partitura*: papel,
  orientação, margens e espaçamento (folhas do tablet e PDF; no telefone, a música se distribui pela
  largura) e notas coloridas para leitura. *Prática*: modo da sessão, entrada e opções, repetição
  lenta, atraso de entrada, efeitos e cursor. *Som*: silêncio, mudo do microfone, contagem inicial,
  altura do Lá4 e atraso da imagem em relação ao som (0 a 500 ms, ajustado de ouvido com o
  metrônomo). Idioma, pasta da biblioteca, verificação de atualizações, escolha de microfone e
  soundfonts do desktop não estão aqui.
- **Tamanho da partitura impressa** é uma porcentagem do tamanho físico automático da pauta, separado do zoom da tela. Um valor maior pode precisar de mais páginas de PDF; um sistema alto demais para uma folha é reduzido para caber. No telefone, a folha na tela é mais estreita que o papel escolhido para o PDF.
- **Abreviar os nomes dos instrumentos depois da primeira página**, desligado no início: usa o `shortInstrumentName` entre aspas de uma pauta nas páginas seguintes da exibição e do PDF; os sistemas da primeira página e as pautas sem nome curto mantêm o nome completo.
- **Decoração das páginas**, em *Opções ▸ Exibição da partitura* e na aba Partitura da página Escrever, vale para a exibição de páginas e a exportação PDF: posição do número da página ou nenhum, se a primeira página é numerada e o primeiro número. Os modelos de cabeçalho e rodapé aceitam `{title}`, `{composer}`, `{page}` e `{pages}`; o cabeçalho começa na segunda página.
- **Jornada de Orfeu**, a aventura do desktop, oferecida uma vez no primeiro início e mantida em
  *Opções ▸ Geral* (continuar, recomeçar). A história, a ordem dos onze capítulos e a solução de
  cada um pertencem ao núcleo (`euterpes/core/quest.py`), compartilhado com o desktop; o aplicativo
  adapta cada tarefa ao toque, destaca o controle a usar e observa quando ela é concluída. No
  telefone, o cartão é recolhido até a tarefa assim que você passa por ele.
- **Exibições do pulso**, como no desktop: além do pêndulo, uma barra de tempos, bola oscilante e
  círculo (Metrônomo, *Exibir*); um toque nelas inicia e para o metrônomo.
- **O ícone** é adaptável, feito a partir do desenho do desktop (`tools/lyre.svg`) por
  `tools/make_icon.py`: o iniciador aplica sua máscara, e ícones temáticos tingem a lira.
- **Telefones** (retrato primeiro; um único aplicativo assume o layout de telefone em tela com
  largura menor que 600 dp ou altura menor que 480 dp, alternando ao girar tablet ou desdobrar
  telefone): Escrever, Praticar, Ferramentas, Biblioteca e Opções (≡) na parte inferior, com
  atalhos para Afinador e Metrônomo na barra de controles; barra superior fina com nome da página
  (título da partitura em Escrever, com Editar, Desfazer, Refazer, texto e comandos de arquivo; em
  Ferramentas, os dois nomes para alternar); abas da faixa ao pé de Escrever, cada uma abrindo uma
  linha com suas seções (Sinais: Articulações, Ornamentos, Dinâmicas e assim por diante) e acima dela
  os símbolos da seção escolhida, com a partitura ainda visível para tocar nas notas; texto no
  lugar da partitura; partitura gravada em papel de 100 mm de largura, para a
  pauta manter tamanho legível e a música fluir pela tela. Reproduzir, parar, posição, Afinador,
  Metrônomo, andamento (seu menu contém a chave do metrônomo), microfone e som permanecem visíveis. A
  Biblioteca põe os detalhes sob a árvore; os controles do Metrônomo quebram linha, e os cartões do
  Afinador rolam.

Ainda não estão no Android: editar títulos na pauta, extrair partes, nomear, ordenar e remover
pautas, verificar extensões e transpor; na Prática, escolher compassos de repetição na partitura e
exportar uma gravação em vídeo; as soundfonts do desktop (a reprodução usa o sintetizador General
MIDI do Android, e o tom do afinador é o padrão), importar pela página Escrever e importar
digitalizações e gravações, traduções e layout paisagem para telefone deitado.

## Compilar

Antes de compilar, gere os wheels do LAME com o NDK 30.0.16248370. Veja as
[instruções atuais de compilação](../../android.md#building).

O projeto Gradle fica em `android/`.

- Abra `android/` no Android Studio, ou execute `gradlew assembleDebug` ali com JDK 17 ou mais novo
  e Android SDK (API 36). No Windows, por exemplo:
  `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…` e depois
  `gradlew assembleDebug`.
- A versão do aplicativo é a do programa, lida em `euterpes/__init__.py`.
- O `pip` do Chaquopy instala os wheels locais do LAME durante a compilação e precisa do
  Python 3.13 no computador, igual ao do aplicativo. Se o `python` padrão for outro, defina
  `euterpes.buildPython=<caminho para um python>` em `android/local.properties`.
- A compilação copia o pacote `euterpes` do repositório para o aplicativo, sem `ui/`, adaptadores do
  desktop e linha de comando, além da fonte Bravura e do ícone como recursos Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` instala num dispositivo ou
  emulador. Para experimentar o layout de tablet num emulador de telefone: `adb shell wm size
  2560x1600` e `adb shell wm density 320` (desfaça com `wm size reset` e `wm density reset`, que
  volta ao layout de telefone enquanto o aplicativo roda).

## Onde fica o código

| Parte | Local |
|---|---|
| Fachada chamada pelo Kotlin (biblioteca, gravação, MIDI, metrônomo, afinador) | `euterpes/mobile.py` |
| Layout de página compartilhado com a visualização do desktop | `euterpes/core/engraving/pages.py` |
| Caminhos do Android (`IS_ANDROID`, pasta privada do aplicativo) | `euterpes/paths.py` |
| A janela: trilho, barra inferior, Opções; escolha do layout | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| Janela do telefone: barra superior, páginas ao pé, controles | `Phone.kt` |
| Páginas | `WritePage.kt`, `LibraryPage.kt`, `ToolsPage.kt` |
| Biblioteca | `LibraryDialogs.kt`, `LibraryPreview.kt` |
| Prática | `PracticePage.kt`, `Practice.kt`, `Piano.kt`, `MidiKeys.kt`; `euterpes/services/app_practice.py` |
| Ferramentas | `MetronomePage.kt`, `BeatViews.kt`; `TunerPage.kt`, `TunerDial.kt`, `TunerChart.kt` |
| Desenho da partitura e cursor | `ScoreView.kt`, `Engraving.kt` |
| Estado e chamadas a Python | `AppState.kt`, `Python.kt` |
| Som: reprodução, cliques, tom | `Player.kt`, `Sound.kt` |
| Audição: microfone e rastreador YIN | `Listening.kt` (testes em `app/src/test/`) |
| Exportar: desenho PDF e PNG, contornos de glifos para SVG; renderização WAV | `Exports.kt`, `Rendering.kt` |
| Gravador SVG (núcleo compartilhado) | `euterpes/core/engraving/svg.py` |
| A aventura: história e regras; textos para toque; cartão | `euterpes/core/quest.py`; `mobile.py`; `Quest.kt`, `QuestCard.kt` |
| Cores e componentes copiados do desktop | `Theme.kt`, `Widgets.kt` |
| Testes da fachada | `tests/test_mobile.py` |
