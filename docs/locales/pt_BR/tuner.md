# O afinador

Abra **Afinador** (**Ctrl+3**).

![A página Afinador](../../../website/assets/screenshots/tuner-light.png)

## Afinar pelo ponteiro

O afinador é um mostrador. O anel externo é uma roda de notas: a nota na janela no alto é a que deve
ser afinada, e as notas a um semitom de cada lado ficam a 45°, para que a seguinte esteja visível.
Gire arrastando o anel, clicando numa nota ao lado da janela, com as setas (esquerda e direita mudam
um semitom; cima e baixo, uma oitava) ou com os botões redondos nas laterais: *‹‹* desce uma oitava,
*‹* desce um semitom, *›* sobe um semitom e *››* sobe uma oitava. Cada nota mostra seu nome e oitava
com a outra grafia: *C4 / B♯3*, *C♯4 / D♭4*. Os nomes seguem *Opções ▸ Geral ▸ Nomes das notas*: no solfejo,
aparecem em solfejo, e nas letras alemãs o B natural é H (e B é B♭). Dentro da
roda, o ponteiro mostra os cents, e o botão redondo **Escutar** fica no centro.

Pressione **Escutar** e toque uma nota de cada vez. O afinador mostra:

- o **nome da nota** no centro;
- um **ponteiro** em um arco de menos 50 a mais 50 cents: inclina-se à esquerda quando a nota está
  baixa e à direita quando está alta;
- a diferença em **cents**, como número.

A no máximo 5 cents da nota, o ponteiro fica na faixa verde e você está afinado. Pressione **Parar de
escutar** ao terminar.

O afinador escuta o microfone. Ele o abre apenas enquanto Escutar está ativo; o que ouve é analisado
imediatamente e nunca guardado. Se o microfone estiver silenciado, a barra inferior avisa; clique
no microfone que fica nela para permitir escutar.

## Afinar de ouvido: o tom

**Tom longo** toca a nota da roda, sustentada, na referência de Lá4 configurada; pressione **Parar o
tom** para encerrá-lo. **Tocar uma vez** faz soar a nota uma vez e deixa-a sumir. Os dois botões têm
a mesma largura.

**Afinar para.** A lista escolhe o que você afina: *Qualquer nota* ajusta o que você tocar, usando a
roda. *Violão*, *Contrabaixo elétrico*, *Ukulele*, *Violino*, *Viola* e *Violoncelo* listam as cordas soltas na
afinação padrão; escolha uma corda e sua nota é selecionada, com a roda girando até ela.

**Tocar uma vez** produz a nota uma vez e deixa-a sumir, como uma corda dedilhada ou percutida: no
som escolhido em *Instrumento (soundfont)*, quando houver; caso contrário, no som próprio do instrumento quando
seu soundfont o tiver; ou então em um tom simples.

**Instrumento.** A lista sob **Instrumento (soundfont)** dá ao tom sustentado seu timbre: o tom de
afinação simples ou um instrumento do seu soundfont que sustente o som (órgãos, cordas friccionadas,
sopros, texturas). Piano, violão ou sino se extinguem naturalmente, então só são oferecidos por
**Tocar uma vez**. Escolher violino, viola ou violoncelo também escolhe o som correspondente para o
tom. Um tom sustentado continua no novo som. Sem um soundfont, a lista só oferece o tom de afinação
simples; adicione um em *Opções ▸ Som* ([Seus próprios soundfonts](soundfonts.md)) ou escolha um no
instalador.

## Nota-alvo

Marque **Definir como nota-alvo** e a roda fica presa à nota exibida: arrastá-la e as teclas de seta deixam de girá-la, enquanto os botões redondos movem a própria nota-alvo, e o ponteiro mede a distância até essa nota ou corda, em vez da nota mais próxima. A
faixa verde fica a 5 cents de cada lado da meta. Desmarque e a roda volta a acompanhar a nota tocada,
com o ponteiro mostrando os cents em relação a ela. É o jeito de afinar uma corda muito desafinada:
você vê quanto girar a cravelha, em vez do nome de outra nota.

## A altura de referência

**Lá4 =** define a frequência do Lá acima do Dó central, de 400 a 480 Hz. Ele nomeia a nota como *Nomes das notas* faz (*Lá4 =* no solfejo, *A4 =* com
letras). O padrão é 440 Hz. Use
415 Hz para muitos conjuntos barrocos. O tom e o ponteiro seguem esse valor.

## Enquanto você afina

**Evolução da afinação** representa em gráfico os desvios em cents durante toda a sessão, do início à
esquerda até agora à direita, com o tempo embaixo. Assim, um desvio lento (uma flauta que desafina à
medida que aquece, por exemplo) aparece como inclinação, por mais tempo que você toque. Sob o
gráfico, a sessão em palavras: duração, parcela afinada e tendência para baixo ou para cima, em
cents por minuto. O resumo conta todas as leituras da sessão, não apenas os últimos minutos.
Leituras a mais de 50 cents, como quando uma corda ainda está longe de sua nota no modo fixo, não
contam como afinação.

Quando você para de escutar, o resumo fica como *Última sessão* até escutar de novo. Nada sobre sua
afinação é guardado: nenhum histórico, nem mesmo os números.
