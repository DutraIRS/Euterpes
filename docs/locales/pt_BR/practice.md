# Praticar

Abra **Praticar** (**Ctrl+2**). O Euterpes toca o restante da música enquanto você toca sua parte e
diz como foi.

![A página Praticar](../../../website/assets/screenshots/practice-light.png)

## Onde ficam as opções

As escolhas da rodada ficam na aba **Praticar** da faixa (aparece apenas nesta página, ao lado de
Exibir): **Parte**, **Andamento**, **Entrada** e **Na partitura**. O painel à esquerda, no
lugar do texto na página Escrever, contém **Repetir**, **Começar a praticar**, **Como foi** e **O que
praticar em seguida**. A aba na divisão o recolhe e expande, e arrastar a divisão define a largura;
ambos são lembrados.

## Começar uma rodada

1. **Parte.** Escolha a pauta que toca: *Mão direita*, *Mão esquerda*, uma pauta pelo nome do
   instrumento (*Flauta*, *Trompa em fá*) ou, se não houver nome, pelo número e clave. Uma voz por
   vez.
2. **Andamento.** Escolha como a música se comporta:
   - **Esperar por mim** para em cada nota até você tocá-la. Teclas pressionadas antes de a música
     chegar a uma nota não contam para ela, certas ou erradas: a música espera em cada nota, por mais
     teclas que você aperte antes.
   - **Manter o andamento** segue no andamento da barra inferior. Cada nota é julgada como *certa*,
     *adiantada*, *atrasada*, *errada* ou *perdida*.
3. **Entrada.** Escolha *Teclas na tela e no computador*, um teclado MIDI (listado como
   *MIDI: nome*; **Procurar teclados MIDI de novo** atualiza a lista) ou *Microfone (uma voz)*.
4. Pressione **Começar a praticar**, ou Tocar na barra inferior (**Ctrl+Espaço**): na página
   Praticar, isso inicia uma rodada. Parar (**Ctrl+.**) encerra e também para o metrônomo.
   **Recomeçar** ao lado de Parar (**Ctrl+R**) reinicia a rodada do começo, ou do início da
   repetição, com as marcas limpas; a rodada inacabada não entra no histórico.

**Você deve ver** o cursor ir à primeira nota. Em Manter o andamento, cada nota é marcada na
partitura durante a execução e, ao parar, um resumo informa quantas notas esperadas foram
encontradas e a parcela no tempo.

Também no grupo **Entrada**:

- **Ouvir também a minha parte** toca sua parte junto com o restante.
- **Fazer soar as notas que toco** faz soar as notas executadas (ativado por padrão).
- **Vale qualquer oitava** aceita a nota correta em qualquer oitava. Útil com microfone ou voz uma
  oitava distante.

### Teclas na tela

Com *Teclas na tela e no computador*, aparece um piano. Clique nele ou use as teclas do computador:
**A W S E D F T G Y H U J** percorrem uma oitava a partir de Dó; **K O L P ; '** continuam; **Z** e
**X** descem e sobem uma oitava. Veja [Atalhos de teclado](keyboard-shortcuts.md#o-teclado-na-tela).

### Microfone

O microfone acompanha uma voz por vez. Abre somente enquanto a prática (ou o afinador) ouve, e nada
do que recebe é guardado. O botão de microfone da barra inferior o silencia em todo o programa. Veja
[Privacidade](privacy.md).

## Atraso de entrada

Cada nota tocada chega ao programa alguns milissegundos depois, e o atraso varia entre entradas.

1. Pressione o botão do metrônomo ao lado da lista de entradas.
2. Toque qualquer nota ou tecla no tempo dos cliques.
3. A distância mediana entre clique e toque é medida e usada como atraso de entrada.

**Você deve ver** “Atraso de entrada: n ms. Está definido para a prática.” Também é possível defini-lo
manualmente em *Opções ▸ Atraso de entrada ao praticar* (0 a 400 ms). Aumente quando notas tocadas no
tempo forem contadas como atrasadas.

## Repetição

Repita os compassos difíceis.

**O jeito mais rápido:** selecione as notas (clique em uma, Shift+clique em outra) e pressione
**Repetir** na barra inferior. Os compassos que contêm essas notas se repetem.

**Outros jeitos:** segure **Alt** e clique ou arraste sobre os compassos da partitura, ou defina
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

Em **Na partitura**, três opções independentes, lembradas:

- **Mostrar o que toquei, como sombra** contorna cada nota tocada em azul, na altura e no momento
  executados, com uma barra azul fina abaixo tão longa quanto a tecla foi mantida. Uma nota correta
  fica contornada ao redor da cabeça escrita, para ser vista também; notas adiantadas, atrasadas e
  erradas ficam separadas. Teclas pressionadas na contagem não deixam sombra.
- **Fazer a nota atual pulsar** faz a nota no cursor crescer e diminuir uma vez. Em Esperar por mim,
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
âmbar se certa, mas adiantada ou atrasada. Faíscas, estrelas, corações e fogos usam todas as cores.
Notas erradas ou perdidas não produzem efeito, e sua cor na partitura mostra o ocorrido.

## Gravar uma rodada e assisti-la de novo

Marque **Gravar esta rodada** acima de *Começar a praticar* e pratique normalmente. Ao terminar,
ela é salva se algo foi tocado. Recomeçar descarta a gravação inacabada. Uma gravação para de crescer
depois de 30 minutos.

**Gravações…** abre as rodadas salvas:

- Escolha uma à esquerda. **Renomear…** dá um nome; **Excluir** a remove do computador.
- **Tocar** mostra a partitura como ela correu: cursor, cor de cada nota julgada, notas tocadas como
  sombras e efeitos escolhidos. Arraste o controle deslizante para qualquer momento.
- A lista sob a partitura contém cada nota adiantada, atrasada, errada ou perdida, com seu momento e
  compasso. Clique em uma para ir a um segundo antes dela.
- Você ouve as outras pautas e o metrônomo como soaram. Com microfone, ouve sua gravação; com
  teclado, as notas executadas no som do programa.
- **Exportar áudio…** salva essa mistura em WAV ou MP3. **Exportar vídeo…** cria um MP4 da partitura
  em execução com o som. Exige [ffmpeg](https://ffmpeg.org/) instalado e no PATH; o Euterpes nunca o
  baixa e o botão fica cinza sem ele.

Cada gravação é uma pasta em `Documents\Euterpes\Recordings\<peça>`, com `take.json` (texto da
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
