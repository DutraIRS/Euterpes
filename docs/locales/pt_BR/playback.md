# Reprodução e metrônomo

![A barra inferior e a página do metrônomo](../../../website/assets/screenshots/metronome-light.png)

## Reproduzir uma partitura

Pressione **Espaço** na partitura, **Ctrl+Espaço** em qualquer lugar ou o botão verde Tocar. O cursor
acompanha a música; pressione de novo para pausar. Você pode rolar durante a reprodução (roda, barras, botão do meio, setas de página):
a visualização fica onde foi deixada e volta a seguir o cursor quando ele reaparece ou depois de
quatro segundos sem interação. **Ctrl+.** para e volta ao início.

Para começar em outro ponto, clique com o botão direito na música e escolha *Tocar a partir daqui*, ou,
em Ler, clique numa nota e pressione Tocar. A **tira sobre a barra inferior** mostra a peça inteira e
até onde ela já foi, com os compassos que se repetem sombreados: deixe o mouse sobre ela para ler qual
compasso está ali, clique para ir a esse compasso ou arraste para percorrer a peça, também durante a
reprodução.

O som vem de um sintetizador
interno, não de uma orquestra amostrada. Para outro som, adicione [seu próprio
soundfont](#seu-proprio-soundfont).

As posições escritas são frações exatas de semibreve no Euterpes; viram segundos apenas na placa de
som, para repetições, quiálteras e mudanças de andamento permanecerem sincronizadas.

A partitura é tocada como um músico a lê: repetições e casas, e o primeiro *D.C.* (da capo) ou
*D.S.* (dal segno) escrito numa nota. Ao fim desse compasso, a música volta ao início ou ao segno e
segue sem repetições (cada uma uma vez, na última casa), parando no fim do compasso marcado *Fine*
para *al Fine*, ou saltando do primeiro sinal de coda para o segundo em *al Coda*. Um *D.S.* sem
segno na partitura é tocado como escrito.

A barra inferior contém:

| Controle | Função |
|---|---|
| Tocar, Parar | Iniciar, pausar e parar. |
| Andamento | Velocidade como porcentagem do andamento escrito, de 25 a 400. A partitura não muda. |
| Metrônomo | Inicia e para o metrônomo. A seta abre a página Metrônomo e define a contagem. O ícone dele, um pêndulo pequeno, oscila enquanto ele bate. |
| Repetir | Repete compassos: os das notas selecionadas ou escolhidos com Alt e arrasto na partitura (ou no painel Praticar). Ficam sombreados, e o botão os nomeia (“Compassos 5 a 8”); um clique nele encerra a repetição. Veja [Praticar](practice.md#repeticao). |
| Velocidade constante | Espaça as notas pelo tempo, para o cursor se mover sempre na mesma velocidade em cada linha. O compasso mais cheio define a velocidade; música densa ocupa mais linhas em vez de se apertar, e somente um compasso longo demais é comprimido. |
| Microfone | Mantém o microfone fechado, independentemente do que o solicite. |
| Som | Silencia o programa inteiro. |

Palavras que alteram o andamento são reproduzidas: *rit.*, *rall.* e *ritardando* desaceleram;
*accel.* e *stringendo* aceleram, gradualmente desde sua nota até *a tempo*, a próxima indicação de
andamento ou palavra desse tipo, uma barra dupla, final ou de repetição, ou o fim. *poco* torna a
mudança menor e *molto*, maior. O metrônomo e a prática acompanham.

Notas sob uma ligadura de expressão soam unidas: cada uma continua soando por um instante sobre a
seguinte, como no legato de um instrumentista, e a última nota da ligadura é solta no tempo.

**Reprodução ▸ Solo** toca apenas uma pauta, como uma das mãos de uma peça para piano; **Todas as
partes** traz as demais de volta, assim como abrir outra peça. O áudio exportado sempre contém todas
as pautas.

Sintaxe, articulações ou dinâmicas não compatíveis podem soar diferente do esperado. O texto é
sempre a autoridade.

## O metrônomo

Há um único metrônomo e uma única chave: o botão **Metrônomo** da barra inferior e **Iniciar** e
**Parar** da página **Metrônomo** (**Ctrl+4**, ou a seta do botão) são a mesma chave. Desligá-lo num
lugar desliga em todos. Ele começa desligado ao abrir o Euterpes.

Enquanto ligado, marca junto com a partitura quando ela toca, em cada tempo e com acento no primeiro
de cada compasso, seguindo fórmula de compasso, anacruse e mudanças de andamento. Ao chegar ao fim, continua por
conta própria no andamento da página Metrônomo. **Parar** encerra partitura e metrônomo juntos,
assim como o fim de uma rodada de prática.

**A página Metrônomo** tem um pêndulo grande, o andamento com nome italiano, **−** (mais devagar) e
**+** (mais rápido), tempos por compasso e **Bater** (bata no andamento desejado e o metrônomo o
acompanha). Também dá para segurar a haste: a altura até onde arrastá-la define o andamento (quanto
mais alto, mais lento, como o peso de um metrônomo mecânico); soltar inicia o metrônomo nesse
andamento, oscilando a partir do lado em que você soltou.
Clique na haste em movimento para parar. O andamento vai de 30 a 250 por minuto. **Exibir** mostra o
pulso de outro modo: uma **barra de tempos** (uma marca por tempo, preenchida durante o compasso),
uma **bola oscilante** (chega a uma ponta em cada clique), um **círculo** (um setor cresce até
completar o círculo no compasso, com uma marca por tempo) ou um **polígono** (uma figura com um
lado para cada tempo: uma bola percorre um lado a cada tempo e bate no seguinte no clique, que se
acende; terminado o compasso, ela está de volta onde começou). O primeiro tempo se acende na cor de
destaque. A página lembra a exibição.

**Contagem antes de a partitura começar** (na página, ou em *Contagem antes de tocar* pela
seta do botão da barra inferior) define quantos compassos, até quatro, o metrônomo marca depois de
você pressionar Tocar e antes de a música começar do início. Por padrão fica *Desligado*: a música
começa de imediato.

Enquanto o metrônomo bate, em qualquer página, o pêndulo pequeno do botão na barra inferior oscila. Desative-o em Opções.

O metrônomo também pode balançar **atrás da partitura**, grande e claro, para você ver o pulso sem tirar os olhos das notas. Marque *Mostrar atrás da partitura* na seta do botão da barra inferior e ajuste ali o **tamanho**: ele aparece enquanto o menu está aberto, então você vê o tamanho ao escolher. Depois disso, aparece sempre que o metrônomo marca, na visualização escolhida na página Metrônomo. As duas escolhas também estão em Opções.

## Seu próprio soundfont

*Opções ▸ Som* permite adicionar um arquivo SoundFont 2 (`.sf2`).

1. Escolha **Adicionar um soundfont…** e selecione o arquivo.
2. Escolha qual instrumento toca em **Som da música** e qual em **Som do tom do afinador** (ou
   mantenha *Sintetizador interno* e *Tom de afinação simples*).
3. **Guardar uma cópia na pasta do próprio programa** copia o arquivo para os dados do Euterpes.
   Caso contrário, ele fica onde está e é lido dali.
4. Em **Seus soundfonts**, **Usar** ao lado de *Sintetizador interno* volta a ele, e **Usar** ao
   lado de um arquivo adicionado antes volta a usá-lo. **Excluir** (para uma cópia) ou **Remover da
   lista** tira um arquivo da lista; seu arquivo original não é alterado.

Uma pauta com som próprio (o `midiInstrument` do LilyPond, escrito ao [atribuir um instrumento a
uma pauta](composition.md)) usa esse som General MIDI do seu soundfont; todas as demais, e aquela
cujo som falta no arquivo, usam o instrumento escolhido. O sintetizador interno tem um som para tudo.

WAV, FLAC, MP3 e Ogg Vorbis exportados usam o som escolhido. Sem soundfont, tudo funciona com o sintetizador interno.
Um arquivo inutilizável é recusado com a explicação.

## Exportar o som

*Exportar como WAV*, *Exportar como FLAC*, *Exportar como MP3* e *Exportar como Ogg Vorbis*
renderizam a execução em segundo plano, com a barra inferior mostrando o progresso, e salvam o
arquivo somente onde você escolheu. Veja [Importar e exportar](import-export.md#audio).
