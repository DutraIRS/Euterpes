# Escrever música

Uma partitura no Euterpes é um arquivo de texto LilyPond `.ly`. Você a escreve de duas formas, lado
a lado na página **Escrever**: no texto e na pauta. As duas alteram o mesmo texto, então você pode
trocar quando quiser.

![A página Escrever](../../../website/assets/screenshots/write-light.png)

## O texto é a verdade

O Euterpes nunca mantém uma cópia separada da música para depois escrever no arquivo. Quando você
clica ou arrasta na pauta, o programa calcula uma pequena alteração no texto e a aplica, como se você
tivesse digitado. Todo o restante do arquivo fica exatamente como você escreveu: comentários,
espaçamento e comandos que o Euterpes desconhece. Desenhos à mão livre e anotações de texto são uma
exceção: ficam num arquivo auxiliar separado.

Assim, **Ctrl+Z** desfaz uma edição na pauta como qualquer digitação, uma ação por vez. As setas
**Desfazer** e **Refazer** ficam na ponta esquerda da faixa, antes das abas, ao lado de Novo, Abrir e Salvar, então
estão disponíveis em qualquer aba; ficam cinza quando não há ação para desfazer ou refazer. Deixe o
mouse sobre uma delas para ler qual passo ela dá; a barra inferior diz o que foi desfeito ou refeito. O
que você digita logo depois de uma edição na pauta é um passo à parte.

## Uma partitura nova

*Arquivo ▸ Novo* (**Ctrl+N**) oferece uma partitura vazia, ou uma **como a que está aberta**: as mesmas
pautas, instrumentos, claves, armadura e compasso, com tantos compassos quantos você pedir e uma pausa
em cada um.

## Escrever no texto

Digite LilyPond. Uma partitura mínima:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Pare de digitar por um instante e a pauta acompanha. A barra inferior toca a música exibida.

**Problemas.** O que o Euterpes não consegue ler fica sublinhado no texto. Deixe o mouse sobre o
sublinhado para saber por quê. Um sinal na barra inferior conta os problemas; clique nele para ir ao
próximo, ou segure **Shift** e clique para ir ao anterior. Uma janela diz o que está errado ali e também
tem *Problema anterior* e *Próximo problema*. Um problema não impede que o restante apareça e toque. O que o leitor preserva, mas não
desenha, não é problema. [Texto da partitura](score-text.md) lista o que é entendido.

**Texto e pauta juntos.** Clique em uma nota na pauta e seu texto é selecionado. Mova o cursor do
texto e a nota correspondente é destacada. O que uma edição na pauta mudou no texto fica colorido até
você fazer outra coisa.

**Encontrar palavras e compassos.** **Ctrl+F** abre sob o texto uma barra que localiza palavras nele, e
a partitura mostra cada lugar; **F3** vai ao próximo e **Shift+F3** ao anterior. **Ctrl+H** também as
substitui, uma ou todas; todas juntas são um só passo para Desfazer. **Ctrl+G** pede o número de um
compasso e vai até ele, no texto e na partitura. Os três estão no menu *Editar*.

**Ocultar o texto.** **Ctrl+T**, a aba na divisão ao lado do texto ou **Texto** na aba Exibir
desloca o texto para a esquerda e o traz de volta, na largura deixada. *Exibir ▸ Mostrar o texto*
faz o mesmo. Arraste a divisão para alargar ou estreitar o texto. O tamanho do texto é definido em
*Opções ▸ Aparência ▸ Tamanho do texto no editor*.

## Escrever na pauta

### Ler e Editar

Uma peça abre em **Ler**: nada feito na pauta a altera — nem clique, arrasto ou tecla. Um clique na
nota muda onde a reprodução começa, para ouvir dali. Pressione **E**, ou *Editar* no grupo **Mouse**,
à esquerda na faixa, para passar a **Editar**, onde cliques selecionam e a paleta, as teclas e os arrastos
mudam a partitura; **E** de novo (ou *Exibir*) volta a Ler. Esse grupo
fica ali em todas as abas. Em Editar, um clique nunca move o cursor de
reprodução, para não atrapalhar. Em Ler, uma alteração tentada diz “Pressione E para mudar a partitura”
numa pequena etiqueta no lugar do clique e na barra inferior;
clicar em uma ferramenta que ativa — marca, acidente, duração, Mover ou modo de Compasso — entra em
Editar e a ativa ali.

A barra inferior sempre diz o que um clique na partitura faz agora: Ler ou Editar, a ferramenta em mãos,
ou que nota uma ligadura de expressão ainda espera.

Em Editar, deixe o mouse sobre uma nota para ler seu nome, seu compasso e seu tempo (“D5 · compasso 14,
tempo 2”). *Opções ▸ Acessibilidade ▸ Sob o mouse* desliga isso.

**Clique com o botão direito** na partitura, ou pressione a tecla **Menu**, para o que pode ser feito
ali: tocar a partir daqui, repetir a partir deste compasso ou até ele; em Ler, também praticar a peça, e
em Editar, transpor, escrever palavras, transformar em pausa ou duplicar. Com uma ferramenta em mãos, um
clique com o botão direito a larga.

### Selecionar

- Clique em uma nota ou pausa para selecioná-la. O clique em nota também a faz soar.
- Arraste um retângulo sobre a pauta para selecionar tudo o que tocar.
- **Shift** ou **Ctrl** e clique acrescenta uma nota à seleção ou a retira.
- **Ctrl+A** seleciona todas as notas e pausas (*Editar ▸ Selecionar todas as notas*).
- Clique na pauta vazia, sem valor de nota escolhido na paleta, para retirar a seleção.

**Onde a reprodução começa.** Em **Ler**, com a música parada ou pausada, clicar numa nota ou na
pauta vazia move o cursor de reprodução para lá; Tocar começa dali. Em **Editar**, os cliques
selecionam e deixam o cursor onde está; *Tocar a partir daqui*, no menu do botão direito, e a [tira
sobre a barra inferior](playback.md#reproduzir-uma-partitura) o movem. O ponteiro mostra o que um clique fará: uma cruz onde escreve nota, a seta
comum em todo o resto (sobre nota seleciona; na pauta vazia move o cursor em Ler). O cursor de texto
serve para o texto digitado, nunca para a pauta.

### Mover

- Com a ferramenta **Mover** ativa (a mão do grupo **Mouse**), pressione uma nota e arraste para cima ou para baixo. Ela sobe ou desce pela pauta, grau a grau;
  ao soltar, a altura muda no texto. Com várias notas selecionadas, pressione uma para mover todas.
- **Acima** e **Abaixo** movem a seleção um grau. **Ctrl+Acima** e **Ctrl+Abaixo** movem uma oitava.
- Arraste uma nota **para o lado** até outro tempo de sua voz e, no mesmo movimento, para cima ou
  para baixo para mudar sua altura. Quando ela faz parte de várias notas selecionadas que se seguem,
  elas se movem juntas: ela ocupa o lugar da nota ou pausa de mesmo comprimento ali, e sua posição
  anterior vira pausa, mantendo a soma do compasso. Um Desfazer reverte. Mover no tempo exige um
  arrasto lateral de mais de uma largura de nota; mover principalmente para cima ou para baixo
  altera apenas a altura.

### A paleta

A paleta fica sobre a pauta, nas abas da faixa:

- **Escrever**: modo do mouse, compassos, anotações, área de transferência e palavras (letras).
- **Notas**: valores, pausas e acidentes (no Android, continuam na aba Escrever).
- **Marcas**: tudo escrito sobre notas para tocar e ler: articulações, ornamentos, dinâmicas, cordas e sopros, dedilhado, oitava, expressão, andamento, repetições e pedais.
- **Partitura**: configuração da peça: clave, tonalidade, fórmula de compasso e títulos.
- **Instrumentos**: adicionar pauta de instrumento, verificar extensões, extrair uma parte e
  transpor.
- **Exibir**: zoom, apresentação da partitura, páginas e texto.

Novo, Abrir, Salvar, Desfazer e Refazer ficam na ponta esquerda, antes das abas, e Importar, Gravar
e Exportar à extrema direita, em todas as abas. **Recortar**, **Copiar**, **Colar**, **Duplicar**,
**Excluir** e **Transpor** ficam depois de Desfazer e Refazer, em cinza enquanto nenhuma nota está
selecionada. Numa janela estreita, Importar, Gravar e Exportar
mostram só os ícones, e esses seis cedem o lugar às abas; o menu *Editar* também os tem.

### Anotações

Na aba **Escrever**, escolha **À mão livre** em **Anotações** e arraste para desenhar, ou escolha
**Bloco de texto** e clique para inserir várias linhas. Os blocos de texto quebram na borda direita
da página. **Bloco LaTeX** aceita um fragmento de texto em LaTeX, inclusive fórmulas como `$x^2$`;
criar ou editar um exige um programa LaTeX: o indicado em Opções (Geral ▸ LaTeX), senão o `pdflatex`
ou o `xelatex`, se instalados. Sem nenhum, o Euterpes no Windows oferece baixar um pequeno
(Tectonic), só se você aceitar; na primeira vez, ele busca na internet os pacotes TeX de que o bloco
precisa. Ativar uma ferramenta aqui passa de Ler para Editar, e Desfazer remove uma marca. Escolha
**Mover anot.** para arrastar
uma marca, clique duas vezes num bloco de texto ou LaTeX para editá-lo, ou selecione-o e pressione
Del para removê-lo. Clique com o botão direito ou pressione Esc para parar a ferramenta.

Escolha **À mão livre** para ativar os controles de cor, espessura (em espaços de pauta) e opacidade
da caneta em **Escrever ▸ Anotações**. A espessura padrão é 0,2; as setas alteram a espessura em 0,1
e a opacidade em 10%. Cada traço mantém suas configurações, inclusive nas exportações renderizadas.

**Tinta em texto**, que aparece sob a cor da caneta enquanto **À mão livre** está escolhido, lê tudo o que você escreveu desde que escolheu a caneta, e as palavras aparecem para você corrigir; **OK** as põe como bloco de texto onde estava a escrita, **Cancelar** deixa a escrita, e um Desfazer traz os traços de volta. A leitura é feita no seu computador, pelo leitor de palavras que vem com o Euterpes. Ele lê letras latinas e gregas, chinês e japonês, não a escrita cirílica, árabe ou coreana.

**Texto na nota** e **Emoji na nota**, no mesmo grupo, acrescentam marcas acima de uma nota, em vez
de posicionar livremente blocos de anotação na página.

No Android, use **Escrever ▸ Anotações** para desenhar ou colocar um bloco de texto ou LaTeX. Escolha **Mover
anotações** para selecionar e arrastar uma marca; use os controles de editar e excluir da marca
selecionada. A caixa **Caneta** define cor, espessura e opacidade. Um telefone não tem programa
LaTeX, então ele mesmo desenha o bloco LaTeX: as fórmulas (`$…$`, `$$…$$`, `\[…\]`, `equation`,
`align`, `gather`) como MathML pela visualização web do telefone, e as palavras com os comandos de
texto comuns (`\textbf`, `\emph`, tamanhos, acentos, `\\`, listas). O resto é recusado dizendo o que
era, para você corrigir. O bloco é guardado como uma imagem do mesmo tamanho da do desktop, então
aparece igual nos dois; as fórmulas podem parecer um pouco diferentes das do TeX.

As anotações são salvas separadamente ao lado da partitura, como
`<score filename>.annotations.json`; mantenha os dois arquivos juntos. Não são texto
LilyPond nem participam do Desfazer do texto da partitura. Veja [exportações](import-export.md#exportar)
para saber quais formatos as incluem. No desktop, uma marca continua junto à nota mais próxima dela
quando se acrescenta ou remove música antes dessa nota.

Clique em um símbolo para ativá-lo e depois nas notas de destino, ou arraste-o sobre uma nota. O
mesmo sinal, palavras, emoji ou letra de ensaio aplicado uma segunda vez o remove. Um acidente
altera só a nota do acorde clicada. **Letra** e **Acorde** funcionam igual: clique no botão, depois
numa nota e digite. Tonalidade, clave ou fórmula de compasso podem ser soltas em qualquer parte do compasso.

| Grupo | Símbolos |
|---|---|
| Valores | semibreve, mínima, semínima, colcheia, semicolcheia, fusa (teclas 1 a 6) |
| Ponto | ponto (.), no grupo *Nota* depois dos valores: aumenta a nota em metade do seu valor |
| Pausas | pausa do mesmo valor (Del); pausas de semibreve, mínima, semínima, colcheia, semicolcheia e fusa, que transformam a seleção na pausa correspondente |
| Acidentes | sustenido (+), bemol (-), bequadro (=), duplo sustenido, duplo bemol; acidente impresso de qualquer forma (!), ou entre parênteses como cortesia (?). Bequadro numa nota sem acidente imprime um bequadro de lembrança. |
| Articulações | legato: uma ligadura de expressão da primeira nota clicada até a última (sobre notas que já têm uma ligadura, uma ligadura de frase, `\(` … `\)`); staccato, staccatissimo, acento, tenuto, marcato, portato; fermata, fermata curta e fermata longa |
| Ornamentos | trinado, mordente, pralltriller, grupeto, arpejo e cesura. A reprodução toca as notas dos ornamentos. Um grupeto escrito com acidentes é desenhado com eles. |
| Linha de trinado | **tr~** usa uma primeira e uma última nota (clique na primeira e depois na última): *tr* sobre a primeira e uma linha ondulada até a última. |
| Cordas e sopros | arco para baixo, arco para cima, harmônico, pizzicato Bartók, tapado, aberto e respiração |
| Oitava | 8va e 8vb: clique na primeira nota e depois na última. As notas soam como antes e são impressas a uma oitava de distância; aplicar novamente às mesmas notas remove o sinal. |
| Dinâmicas | de ppp a fff, sfz e fp; crescendo e decrescendo, como reguladores ou *cresc.* e *dim.* com linha tracejada. A reprodução os segue. Com várias notas selecionadas, um regulador vai da primeira à última. Para *p* < *f*: selecione, escolha crescendo, clique na primeira e escolha *p*, na última e escolha *f*. |
| Expressão | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, em itálico na nota selecionada; *T* (**Texto na nota**, em Anotações) escreve outras palavras. Sua caixa, como a de Títulos, tem um botão **☺** que abre uma grade de símbolos e emoji (sinais musicais, setas, matemática e grego, letras acentuadas, emoji) para inserir no texto |
| Andamento | indicação na nota selecionada: palavra (Allegro, Andante… ou a sua), semínimas por minuto, ou ambos, como `\tempo "Allegro" 4 = 132`; ao escolher uma palavra, sua velocidade habitual é oferecida. *rit.*, *accel.* e *a tempo* em itálico. |
| Repetições | repetir compassos, e repetição com duas voltas: ativadas como uma ligadura de expressão, clique na nota em que a repetição começa e depois na nota em que termina (com duas voltas, o compasso dessa última nota é a primeira volta e o compasso seguinte, a segunda); segno; coda; *D.C. al Fine*, *D.S. al Coda* e *Fine* na nota selecionada |
| Pedal | pisar o pedal de sustentação (*Ped.*), soltar (✱), trocar (levantar e pisar de novo) na nota selecionada; repetir remove. As notas continuam até o pedal ser solto, e o pedal de um piano sustenta as duas mãos. O pedal **sostenuto** (*Sost. Ped.* e o sinal de soltá-lo) sustenta apenas as notas já soando quando abaixado. **Una corda** e **tre corde** aplicam e soltam o pedal suave: notas tocadas sob ele soam mais baixas. Cada pedal é independente: definir um não altera os outros. A ferramenta de linha de pedal desenha o pedal como uma linha da primeira nota clicada até a última. |
| Tremolo de duas notas | **a~b** usa duas notas seguidas e de mesmo valor (clique na primeira e depois na segunda) e as escreve como um tremolo entre elas, `\repeat tremolo`; aplicar de novo às mesmas notas o remove. É desenhado como um só e soa alternando as duas notas. Clique em vez disso na última nota de uma sequência mais longa e a sequência é tomada de duas em duas, um tremolo para cada par, como as partes de cordas escrevem um tremolo que se move. |
| Segunda voz | **2nd** põe o compasso da nota clicada em duas vozes: o compasso continua como estava, e uma segunda voz, com hastes para baixo, recebe uma pausa na qual você pode clicar para escrever notas. |
| Tercinas e apojaturas | **Tercina** divide uma nota numa tercina da mesma duração. As duas ferramentas de apojatura escrevem uma antes da nota, um grau acima. |
| Dedilhado | números 0 a 5 acima da nota, definidos no grupo Dedilhado da aba Marcas na nota clicada; trocados por MusicXML |
| Glissando | linha de uma nota à próxima, tocada como deslizamento pelos semitons entre elas; definido na aba Marcas |
| Tremolo | traços na haste, tocados como repetição; na aba Marcas, em colcheias, semicolcheias ou fusas. Para tremolo entre duas notas, use o tremolo de duas notas acima. |
| Cesura e respiração | uma cesura é desenhada pela linha superior e ouvida como um tempo de silêncio; uma respiração é ouvida como breve interrupção antes da próxima nota. Ambas ficam na aba Marcas. |
| Barras | barras dupla e final, escritas no fim do compasso da nota clicada |
| Claves | sol, dó na 4ª linha (tenor), fá, dó na 3ª linha (contralto) |
| Fórmulas de compasso | 2/4, 3/4, 4/4, 6/8, 5/4, 7/8, e *Outra fórmula de compasso…* para qualquer outra, como 3+2/8 |

Escolher um valor muda as notas selecionadas para ele, e **novas notas recebem esse valor**.

### Escrever notas novas

- Com um valor escolhido, clique num espaço vazio da pauta: uma nota é escrita ali, dentro de uma
  pausa ou depois da última nota. Acima ou abaixo da pauta, as linhas suplementares de que a nota
  precisaria são desenhadas de leve sob o ponteiro, para você ver onde ela cai antes de clicar.
- Pressione **A** a **G** para adicionar essa nota após a seleção, no valor escolhido.
- Solte um valor da paleta na pauta para escrever uma nota onde ele cair.

### Editar várias notas

Selecione e depois:

| Para | Faça |
|---|---|
| Copiar, recortar, colar | **Ctrl+C**, **Ctrl+X**, **Ctrl+V**. As notas são coladas após a selecionada. |
| Duplicar | **Ctrl+D** cola uma cópia logo após a seleção. |
| Excluir | **Del** ou **Backspace** transforma as notas em pausas. |
| Transpor | *Editar ▸ Transpor…* (**Ctrl+Shift+T**), por intervalo, acima ou abaixo, ou *Para uma tonalidade*, nas notas selecionadas ou na partitura inteira. |
| Títulos | *Partitura ▸ Títulos*, ou dê um duplo clique nos títulos no topo da página: dedicatória, título, subtítulo, compositor e número de catálogo (*Op.*, *BWV*), escritos no `\header`. A imagem sobre o nome do compositor permanece. Um Desfazer reverte. |

Cada operação é um passo para Desfazer, e nenhuma nota fora da seleção muda.

Todas também estão no menu *Editar*.

## Compassos inteiros

Ative uma ferramenta de **Compasso** (*Escrever ▸ Compassos*): **Todas as pautas**, ou **Esta pauta**
para mover só a música de uma pauta. Um **⊕** aparece sobre cada barra (sobre cada pauta em *Esta
pauta*): clique para escrever um compasso vazio ali. **Arraste** um compasso sobre outro para movê-lo
àquela posição. Clique num compasso para escolhê-lo; **Shift** e clique noutro escolhem todos entre
eles, e arrastar um move todos. Depois use *Ações de compasso* sob as duas ferramentas, ou as teclas:

| Para | Faça |
|---|---|
| Inserir compasso vazio antes | **Ins** |
| Adicionar compasso vazio ao fim | *Ações de compasso ▸ Adicionar um compasso vazio no fim* |
| Duplicar | **Ctrl+D** |
| Excluir | **Del** |
| Esvaziar, deixando pausas | *Ações de compasso ▸ Esvaziar: pausas* |
| Mover antes ou depois | **Alt+Esquerda**, **Alt+Direita** |

Numa única pauta, inserir, duplicar ou excluir um compasso desloca a música posterior dessa pauta, e
pausas completam o fim de qualquer pauta mais curta. Sinais entre compassos, como mudança de
tonalidade ou repetição, ficam no lugar quando os compassos se movem. Cada ação permite um Desfazer.

Toda mudança é conferida: se cada compasso de cada pauta não tiver exatamente as notas certas depois,
nada muda e a barra inferior informa. Isso ocorre com música escrita de formas incomuns, como vozes
atravessando barras ou `\parallelMusic`, e quando uma mudança colocaria um compasso numa posição de
outro tamanho. Altere esses compassos no texto.

## Tonalidades, fórmulas de compasso e claves

Arraste uma clave ou fórmula de compasso da paleta para uma nota para inserir `\clef` ou `\time` antes dela. Para
uma nova tonalidade, escolha uma no grupo **Tonalidade** da aba Partitura e clique numa nota (sete
comuns ou *Outra tonalidade…* para todas as trinta); ela é escrita como `\key d \major` no início
desse compasso. Mudança de tonalidade ou de fórmula de compasso vale em todas as pautas; uma pauta transpositora
recebe a tonalidade lida (Ré maior real é Mi maior para clarinete em si bemol); uma clave muda apenas
sua pauta. Adicione pautas completas de instrumentos pelo **Adicionar instrumento** da aba
Instrumentos ([Composição](composition.md)).

## Tocar enquanto escreve

Toque a partitura a qualquer momento: **Espaço** enquanto você trabalha na partitura, **Ctrl+Espaço** em
qualquer lugar, também no texto. Pautas sem nota em uma linha ficam omitidas nessa
linha, como o prelúdio de Rachmaninoff pede, e os cliques ainda encontram a pauta correta.

As linhas da partitura são espaçadas a partir do que está desenhado: quando notas, sinais ou
palavras de uma pauta tocam os da pauta abaixo, essa linha é desenhada novamente com espaço entre
elas. O nome de um instrumento fica à esquerda da primeira linha, e seu nome curto, quando o arquivo o
dá, à esquerda das seguintes, sem sobrepor as chaves; um nome de
várias palavras ocupa duas linhas quando isso reduz a largura de sua coluna. Uma palavra que seria
cruzada por uma ligadura de expressão é afastada dela, e um sinal de oitava sobre várias vozes de uma
pauta é desenhado apenas uma vez.

## As páginas da partitura

A partitura pode mostrar uma página por vez (**Exibir ▸ Mostrar uma página de cada vez**, Ctrl+Shift+P),
virando com **Ctrl+Esquerda** e **Ctrl+Direita** ao lado das setas acima da partitura, ou seguir o
cursor numa única linha musical. Uma página é uma folha: *Opções ▸ Visão da partitura ▸ Papel* o escolhe — A3, A4, A5,
Letter, Legal ou Tabloid; tamanho próprio em milímetros; em pé ou deitado — e as quebras ficam em
barras para nenhuma linha musical ser cortada ao meio. O papel é A4 com margens de 2 cm até outra
escolha; *Ajustar à janela* dá às páginas o tamanho da janela.

*Exibir ▸ Ajustar à largura* (**Ctrl+0**) regula o zoom para que as linhas de uma página encham a janela
de um lado ao outro, com as margens da página fora da vista. **Ctrl** e a roda também mudam o zoom, e a
nota sob o ponteiro fica onde está.

A página na tela é uma prévia da impressão: *Exportar como PDF* organiza as mesmas páginas no mesmo
papel e tamanho em que seriam impressas.

## Partitura com qualidade de impressão

A pauta editada usa o desenho rápido próprio do Euterpes. Com o [LilyPond](https://lilypond.org/)
instalado, *Exportar* também oferece PDF, PNG e SVG gerados pelo LilyPond, além da visualização de
impressão. O LilyPond é procurado nos locais habituais; se não for encontrado, indique onde está em
Opções. Quando o LilyPond não consegue gerar uma partitura, uma janela mostra o que ele disse, com um
botão **Ir para a linha**. Veja [Gerar a partitura com o LilyPond](lilypond.md).

## Segurança

Arquivos LilyPond podem conter programas (Scheme). O leitor do Euterpes não os executa, mas o
LilyPond executa ao gerar a partitura. Não gere uma partitura de alguém em quem você não confia sem
antes tê-la lido.
