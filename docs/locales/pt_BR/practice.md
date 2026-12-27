# Praticar

Abra **Praticar** (**Ctrl+2**). O Euterpes toca o restante da música enquanto você toca sua parte e
diz como foi.

![A página Praticar](../../../website/assets/screenshots/practice-light.png)

## Onde ficam as opções

A aba **Praticar** da faixa (aparece apenas nesta página, ao lado de Exibir) começa com o que toda
rodada precisa: **Começar a praticar** e **Recomeçar**, sua **Parte** e o **Andamento**. O que se define
uma só vez fica atrás do botão **Configuração**, que diz em que você toca suas notas: pressione-o para
mostrar ou recolher **Entrada** e **Na partitura**. Ao lado desta aba ficam três exercícios, cada um com
aba e pauta próprias: o [jogo de ritmo](#jogo-de-ritmo), a [leitura à primeira
vista](#leitura-a-primeira-vista) e o [ditado](#ditado). Nenhum deles mexe na peça aberta, e as escolhas de cada um são lembradas. No [aplicativo Android](android.md), os três são abas da página Praticar. O painel à esquerda, no
lugar do texto na página Escrever, contém **Como foi**, **Repetir**, **Gravação** e, embaixo, **O que
praticar em seguida**. A aba na divisão o recolhe e expande, e arrastar a divisão define a largura;
ambos são lembrados.

## Começar uma rodada

1. **Parte.** Escolha a pauta que toca: *Mão direita*, *Mão esquerda*, uma pauta pelo nome do
   instrumento (*Flauta*, *Trompa em fá*) ou, se não houver nome, pelo número e clave. Marque várias para tocá-las juntas, como as duas mãos.
2. **Andamento.** Escolha como a música se comporta:
   - **Esperar por mim** para em cada nota até você tocá-la. Teclas pressionadas antes de a música
     chegar a uma nota não contam para ela, certas ou erradas: a música espera em cada nota, por mais
     teclas que você aperte antes.
   - **Manter o andamento** segue no andamento da barra inferior. Cada nota é julgada como *certa*,
     *adiantada*, *atrasada*, *errada* ou *perdida*. Uma tecla errada tocada onde cabia uma nota é
     um só erro: conta como errada, não também como perdida.
3. **Entrada**, atrás de **Configuração**. Escolha *Teclas na tela e no computador*, um teclado MIDI
   (listado como *MIDI: nome*; **Procurar teclados MIDI de novo** atualiza a lista) ou *Microfone (uma voz)*.
4. Pressione **Começar a praticar**, ou Tocar na barra inferior (**Espaço** na partitura,
   **Ctrl+Espaço** em qualquer lugar): na página Praticar, isso inicia uma rodada. Parar (**Ctrl+.**) encerra e também para o metrônomo.
   **Recomeçar**, ao lado de *Começar a praticar* (**Ctrl+R**), reinicia a rodada do começo, ou do início da
   repetição, com as marcas limpas; a rodada inacabada não entra no histórico.

**Você deve ver** o cursor ir à primeira nota. Em Manter o andamento, cada nota é marcada na
partitura durante a execução e, ao parar, um resumo informa quantas notas esperadas foram
encontradas e a parcela no tempo.

Também no grupo **Entrada**:

- **Ouvir também a minha parte** toca sua parte junto com o restante.
- **Fazer soar as notas que toco** faz soar as notas executadas (ativado por padrão).
- **Vale qualquer oitava** aceita a nota correta em qualquer oitava. Útil com microfone ou voz uma
  oitava distante.

### Quanto tempo cada nota é segurada

Em Manter o andamento, e no jogo de ritmo e na leitura à primeira vista, a nota também é julgada ao
terminar: solta bem antes do fim, fica *curta demais*; segurada bem além dele, até a nota seguinte
ou uma pausa, fica *segurada demais*. Cada uma é uma segunda marca numa nota já encontrada, na cor
das notas adiantadas e atrasadas, e contada abaixo do resumo só quando ocorre. Uma nota segurada de menos ou demais conta como
metade de uma nota certa no número grande, e uma rodada só é perfeita com cada nota segurada por toda
a sua duração.

As teclas e um teclado MIDI sempre informam quando uma nota é solta, e o pedal de sustentação de um
teclado MIDI conta: uma tecla solta com o pedal abaixado fica segurada até o pedal subir. O
microfone só ouve o fim de uma nota de um instrumento que sustenta o som, como flauta, violino ou
voz. Piano e violão se apagam sozinhos, então com o microfone suas durações não são julgadas, nem as
notas dos jogos, que não indicam instrumento.

### Teclas na tela

Com *Teclas na tela e no computador*, aparece um piano, com todas as 88 teclas, de Lá0 a Dó8. Numa janela baixa, ele
fica recolhido quando a página abre; a aba dele o levanta. Clique nele ou use as teclas do computador:
**A W S E D F T G Y H U J** percorrem uma oitava a partir de Dó; **K O L P ; '** continuam; **Z** e
**X** descem e sobem uma oitava. Veja [Atalhos de teclado](keyboard-shortcuts.md#o-teclado-na-tela).

### Microfone

O microfone acompanha uma voz por vez. Abre somente enquanto a prática (ou o afinador) ouve, e nada
do que recebe é guardado. O botão de microfone da barra inferior o silencia em todo o programa. Veja
[Privacidade](privacy.md).

## Atraso de entrada

Cada nota tocada chega ao programa alguns milissegundos depois, e o atraso varia entre entradas.

1. Pressione **Calibrar** ao lado da lista de entradas.
2. Toque qualquer nota ou tecla no tempo dos cliques.
3. A distância mediana entre clique e toque é medida e usada como atraso de entrada.

**Você deve ver** “Atraso de entrada: n ms. Está definido para a prática.” Também é possível defini-lo
manualmente em *Opções ▸ Praticar ▸ Atraso de entrada ao praticar* (0 a 400 ms). Aumente quando notas tocadas no
tempo forem contadas como atrasadas.

## Repetição

Repita os compassos difíceis.

**O jeito mais rápido:** selecione as notas (clique em uma, Shift+clique em outra) e pressione
**Repetir** na barra inferior. Os compassos que contêm essas notas se repetem. O botão os
nomeia, em todas as páginas, e um clique nele encerra a repetição.

**Outros jeitos:** clique com o botão direito num compasso e escolha *Repetir a partir daqui* ou
*Repetir até aqui*. Ou segure **Alt** e clique ou arraste sobre os compassos da partitura, ou defina
*Do compasso* e *até* no painel esquerdo; depois pressione **Repetir** ou marque **Repetir compassos**.
Sem notas selecionadas, Repetir usa os compassos escolhidos assim (1 a 4, se nunca houve escolha).

Os compassos repetidos recebem sombra na partitura, e a reprodução volta ao início ao chegar ao fim,
inclusive na reprodução comum.

Marque **Começar devagar e acelerar** para *Começar em* uma porcentagem do andamento escrito e
*Acelerar* um passo *a cada vez*, até 100%. A caixa Andamento volta a valer quando a repetição
é desligada.

Em **Esperar por mim**, a música espera pelas notas da repetição em toda volta. Em **Manter o
andamento**, cada volta é julgada separadamente, e as marcas mostram a volta em curso. Somente notas
dentro da repetição contam no resultado.

## O que a partitura mostra durante a execução

Em **Na partitura**, atrás de **Configuração**, três opções independentes, lembradas:

- **Mostrar o que toquei, como sombra** contorna cada nota tocada em azul, na altura e no momento
  executados, com uma barra azul fina abaixo tão longa quanto a tecla foi mantida. Uma nota correta
  fica contornada ao redor da cabeça escrita, para ser vista também; notas adiantadas, atrasadas e
  erradas ficam separadas. Teclas pressionadas na contagem não deixam sombra.
- **Fazer a nota no cursor pulsar** faz a nota crescer e diminuir uma vez. Em Esperar por mim,
  o acorde esperado “respira” até ser tocado.
- **Mostrar a duração das notas como barras** desenha depois de cada nota uma barra tão longa quanto
  sua duração, como num piano roll, colorida segundo a execução.

## Como num jogo de ritmo

Para a sensação de um jogo de ritmo, escolha **Acompanhar** na aba Exibir da faixa (ou *Exibir ▸ Acompanhar o cursor
em uma linha*):
a peça vira uma linha contínua no meio da visualização; clave, tonalidade e compasso ficam fixos à
esquerda; e os compassos deslizam até um cursor parado. Com o cursor **Ponto saltitante**
(*Opções ▸ Praticar ▸ Estilo do cursor*), uma bola pousa em cada nota no momento. O estilo (barra,
ponto, ponto saltitante ou emoji) vale assim que escolhido, tanto na reprodução quanto na prática.

*Opções ▸ Praticar* também escolhe os **efeitos**. Na nota acertada, **Pulsar a cabeça de cada nota acertada** faz a
cabeça dela crescer uma vez, e **Aumentar e sacudir a nota inteira que você acertar** sacode a nota
inteira; a pulsação da nota no cursor, enquanto ela espera, é uma opção à parte, acima: **Fazer a
nota no cursor pulsar**. Os demais irrompem de cada nota acertada: halo crescente, aura
brilhante, faíscas, estrelas, corações flutuantes ou **fogos de artifício** (faíscas que sobem,
arqueiam e caem), isolados ou juntos. Halo e aura dizem como foi a nota: verde se certa e no tempo,
âmbar se certa, mas adiantada ou atrasada (ou as cores escolhidas em *Opções ▸ Acessibilidade ▸
Cores do resultado*). **Movimento calmo**, na mesma página Acessibilidade, para todos esses
movimentos de uma vez. Faíscas, estrelas, corações e fogos usam a paleta escolhida em *Cores dos efeitos*: todas as cores, a menos que você escolha outra.
Notas erradas ou perdidas não produzem efeito, e sua cor na partitura mostra o ocorrido.

## Jogo de ritmo

A aba **Ritmo** mostra alguns compassos de ritmo para tocar no tempo. A música é feita como uma
frase: um compasso volta, outro responde, e o último fecha numa nota longa.

1. Escolha um **nível**: *1* tem semínimas e mínimas (em 3/4 o último compasso fecha numa mínima pontuada); *2* acrescenta pausas, mínimas pontuadas e
   semibreves; *3* acrescenta colcheias; *4* acrescenta notas pontuadas, pausas de colcheia e 6/8;
   *5* acrescenta semicolcheias, síncopes e 5/4; *6* acrescenta notas ligadas além da barra de
   compasso, 9/8 e 12/8. Escolha quantos **Compassos** (1 a 8) e o **Andamento**, em tempos por
   minuto.
2. **Escutar**, ou Tocar na barra inferior, toca o ritmo depois de um compasso de cliques, para você ouvir como ele é.
3. Pressione **Iniciar**, ou Espaço. Depois de um compasso de cliques, toque o ritmo: pressione
   qualquer tecla do computador ou o botão **Bater**, ou toque qualquer nota na entrada escolhida
   na aba Praticar, um teclado MIDI ou o microfone. Segure cada nota por toda a sua duração: uma
   mínima é segurada por dois tempos (veja [Quanto tempo cada nota é
   segurada](#quanto-tempo-cada-nota-e-segurada)). A altura nunca conta. **Clique em
   cada tempo** mantém os cliques enquanto você toca. **Parar**, ou Esc, encerra a rodada.

**Você deve ver** cada nota colorida na pauta à medida que é julgada, como em Manter o andamento:
no tempo, adiantada, atrasada ou perdida, com a mesma tolerância e o mesmo [atraso de
entrada](#atraso-de-entrada). No fim, um número grande dá a proporção no tempo, e uma linha abaixo
conta cada tipo. Pressione **Iniciar** para tentar os mesmos compassos de novo, ou **Novo ritmo**
para outros.

## Leitura à primeira vista

A aba **Leitura à primeira vista** mostra alguns compassos que você nunca viu, para tocar uma vez,
à primeira vista, no tempo e na altura escrita.

1. Escolha um **nível** (o mesmo do ditado, abaixo), quantos **Compassos**, uma clave e o
   **Andamento**. Cada nível começa num andamento lento próprio.
2. Leia os compassos. **Escutar**, ou Tocar na barra inferior, os toca, se você quiser ouvi-los antes; **Novos compassos** cria
   outros.
3. Pressione **Iniciar**, ou Espaço. Depois de um compasso de cliques, toque os compassos uma vez na
   entrada escolhida na aba Praticar: um teclado MIDI, o microfone ou o piano na tela. **Parar**, ou
   Esc, encerra a rodada.

**Você deve ver** cada nota colorida à medida que é julgada, altura e tempo juntos, como numa rodada
de prática, e no fim a proporção certa e uma linha que conta cada tipo.

## Ditado

A aba **Ditado** toca uma melodia curta para você escrever, numa pauta própria dentro da aba. As
ferramentas de escrita ficam na faixa da aba, e a peça aberta nunca é alterada.

1. Escolha um **nível**: *1* anda por graus conjuntos em dó, sol ou fá maior, em semínimas e
   mínimas; *2* acrescenta terças, pausas, ré e si bemol maior; *3* acrescenta saltos até a quinta
   e colcheias; *4* acrescenta notas pontuadas, 6/8 e tonalidades de três sustenidos ou bemóis; *5*
   acrescenta tonalidades menores, ligaduras de prolongamento, articulação e dinâmica; *6*
   acrescenta saltos amplos, semicolcheias e tonalidades de quatro sustenidos ou bemóis. Escolha quantos **Compassos** e uma clave. A tonalidade e a fórmula de
   compasso aparecem acima da pauta. Como no jogo de ritmo, um compasso volta, outro responde, e a
   melodia volta à tônica.
2. **Tocar** toca a melodia depois de um compasso de cliques. Toque-a quantas vezes quiser.
3. Escreva o que ouvir na pauta, que já tem a clave, a tonalidade e a fórmula de compasso da
   melodia: escolha uma figura em **Nota** e clique na pauta, como na página Escrever, só que aqui
   uma nota não soa ao ser colocada, com **Pausas**, **Acidentes**, **Articulações** e **Dinâmicas** ao lado. A ligadura (‿) em **Nota**
   liga a nota clicada à próxima, para uma nota sustentada além da barra de compasso (nível 5).
   Com **Dar a primeira nota**, a pauta começa com a primeira nota da melodia. **Desfazer** (ou Ctrl+Z) desfaz a última mudança,
   e **Limpar** recomeça.
4. Pressione **Conferir**.

**Você deve ver** a soma de 100 e, abaixo dela, seis critérios, cada um julgado por si:

- **Intervalos** (20): os passos de cada nota para a seguinte. Uma melodia escrita um tom acima tem
  todos os intervalos certos.
- **Altura** (20): as próprias notas, na oitava certa.
- **Ritmo** (20): onde cada nota começa e quanto dura (uma ligadura une suas notas).
- **Articulação** (15): staccato, acentos e as demais marcas.
- **Dinâmicas** (10): a dinâmica de cada nota.
- **Pausas e ligaduras** (15): as pausas, onde ficam e quanto duram, e as notas ligadas.

Quando a melodia não tem marcas de um tipo, esse tipo acompanha as notas que você tem no momento
certo, de modo que uma pauta vazia não pontua. A melodia aparece então sob a sua resposta como foi
escrita, cada nota verde quando sua resposta a tem na altura e no momento certos e vermelha quando
não tem. **Tocar** continua tocando a melodia, e **Tocar a sua** toca a sua resposta como está
escrita, para você ouvir onde as duas se separam. **Nova melodia** cria outra.

## Gravar uma rodada e assisti-la de novo

Marque **Gravar esta rodada** no painel à esquerda e pratique normalmente. Ao terminar,
ela é salva se algo foi tocado. Recomeçar descarta a gravação inacabada. Uma gravação para de crescer
depois de 30 minutos.

**Gravações…** abre as rodadas salvas:

- Escolha uma à esquerda. **Renomear…** dá um nome; **Excluir** a remove do computador.
- **Tocar** mostra a partitura como ela correu: cursor, cor de cada nota julgada, notas tocadas como
  sombras e efeitos escolhidos. Arraste o controle deslizante para qualquer momento, ou
  clique na partitura para ir ao momento em que a rodada estava ali.
- A lista sob a partitura contém cada nota adiantada, atrasada, errada ou perdida, com seu momento e
  compasso. Clique em uma para ir a um segundo antes dela.
- Você ouve as outras pautas e o metrônomo como soaram. Com microfone, ouve sua gravação; com
  teclado, as notas executadas no som do programa.
- **Exportar áudio…** salva essa mistura em WAV ou MP3. **Exportar vídeo…** cria um MP4 da partitura
  em execução com o som. Exige [ffmpeg](https://ffmpeg.org/) instalado e no PATH; o Euterpes nunca o
  baixa e o botão fica cinza sem ele.

Cada gravação é uma pasta em `Documents\Euterpes\Recordings\<piece>`, com `take.json` (texto da
partitura como estava, notas e marcas) e, com microfone, `microphone.wav`.

## O que praticar em seguida

Cada rodada encerrada alimenta um pequeno histórico de onde as notas deram errado. O painel cria
até três sugestões: uma mão e compassos que continuam falhando (com **Repetir estes compassos**);
uma parte que falha muito mais que as demais (pratique-a sozinha primeiro); o hábito de tocar adiantado
ou atrasado (pratique com o metrônomo); ou um tipo de nota que falha mais que o restante: saltos de
sexta ou mais, notas com acidentes, ritmos pontuados ou sincopados, passagens rápidas, notas em
linhas suplementares, acordes ou armadura.

Notas adiantadas e atrasadas não contam como erros, só as erradas e perdidas; são contadas à parte
para indicar se você tende a apressar ou atrasar (pelo menos 5 notas adiantadas ou atrasadas, um
quarto das tocadas). Um deslize isolado não é padrão: um tipo de nota precisa de pelo menos 8
tentativas e 3 erros, e um compasso deve falhar em duas rodadas. Até haver dados suficientes, o
painel diz “Continue praticando e as sugestões aparecerão aqui”.

Somente contagens são mantidas: nunca as notas tocadas ou o nome da peça (uma peça é distinguida por
um hash de suas notas). Contagens antigas perdem peso, e no máximo 200 peças são lembradas. Elas ficam
em `practice-progress.json` na pasta de dados local. **Esquecer meu histórico** exclui o arquivo.
