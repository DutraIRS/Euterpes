# Composição: instrumentos, extensões e partes

O grupo **Instrumentos** da aba **Partitura** adiciona instrumentos a uma partitura, verifica se
cada pauta cabe no que seu instrumento consegue tocar e salva uma pauta como uma parte separada.
Cada alteração é feita no texto, então **Ctrl+Z** a desfaz. (Antes essas ferramentas tinham uma
página própria; agora ficam com as outras ferramentas de escrita.)

## Adicionar um instrumento

Pressione **Adicionar instrumento** e escolha um no menu. A pauta é adicionada sob as demais, com
o nome do instrumento (desenhado à esquerda da primeira linha, como em uma partitura impressa), a
clave, a tonalidade da partitura e pausas. O Euterpes leva você à página Escrever para preenchê-la.

Um instrumento transpositor é escrito como o músico lê e tocado em altura real: a pauta de um
clarinete em si bemol é escrita um tom acima do som produzido, em sua própria tonalidade, e o
Euterpes sabe disso (o `\transposition` do LilyPond).

Os instrumentos são flautim, flauta, oboé, clarinete em si bemol, fagote, trompa em fá, trompete em
si bemol, trombone, tuba, violino, viola, violoncelo, contrabaixo e piano.

## Alterar o instrumento de uma pauta

Pressione **Alterar instrumento**, escolha a pauta e depois o instrumento (uma partitura com uma
única pauta lista os instrumentos imediatamente). O Euterpes escreve nessa pauta o nome, o som
(`midiInstrument`), a transposição e a clave do instrumento; as notas permanecem como escritas, e
as demais configurações da pauta também. Um piano não altera nenhuma clave, pois suas duas pautas
usam uma cada. Música escrita fora de qualquer `\new Staff` recebe uma pauta. Se uma pauta não puder
ser alterada sem modificar outra — como quando duas pautas compartilham a música que contém a clave
delas — o Euterpes avisa e deixa o texto intacto.

Com uma [soundfont](playback.md#sua-propria-soundfont), a pauta passa a usar o som do instrumento.

## Verificar a extensão de uma pauta

Pressione **Instrumentos…**. A janela **Instrumentos** abre ao lado da partitura, sem bloqueá-la.
Em **Uma pauta da partitura**, escolha uma **Pauta**. O Euterpes deduz o instrumento pelo nome da
pauta e verifica imediatamente sua extensão; mude **Tocado por** para comparar com outro. O
resultado é “Todas as notas cabem” ou uma lista das notas fora da extensão, com seus compassos.
Clique em uma para vê-la selecionada na partitura, enquanto a janela permanece aberta para a
próxima. **Usar nesta pauta** atribui o instrumento à pauta. A janela também pode adicionar,
nomear, ordenar e remover pautas, além de extrair uma parte.

As extensões são escritas, da nota prática mais grave à mais aguda. Numa pauta que tenha
instrumento, as notas fora de sua extensão são desenhadas em vermelho na tela; exportações e
impressões permanecem iguais.

## Extrair uma parte

Pressione **Extrair parte** e escolha a pauta no menu (ou pressione **Extrair esta parte…** na
janela Instrumentos). O Euterpes salva essa pauta como uma partitura própria, no arquivo escolhido:
o texto da partitura com as outras pautas removidas, de modo que a parte preserve ligaduras,
dinâmicas, palavras e letras. O original não é alterado.
