# A biblioteca

A biblioteca é uma pasta onde o Euterpes guarda suas peças juntas, como o Calibre guarda livros.

![A página Biblioteca](../../../website/assets/screenshots/library-light.png)

## Escolher onde ela fica

O instalador do Windows pergunta na página *Biblioteca*; a sugestão é
*Documents\Euterpes\Library*, ou a pasta usada anteriormente. Escolha qualquer pasta. Reinstalar
mantém a biblioteca no lugar e não acrescenta nada. Com o ZIP portátil e no Linux, onde o instalador
não pergunta, o Euterpes pergunta **Onde ela deve ficar?** na primeira abertura. Você pode mudar
depois com **Mudar o local da biblioteca…** na página Biblioteca; **Escolher uma biblioteca…**
aparece quando ainda não há uma.

Uma biblioteca nova recebe dez peças para experimentar, separadas em pastas por período e depois
por autor (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *O Epitáfio de Seikilos*, em *Antiguidade* (a partitura com a qual o Euterpes abre, com o
  desenho de Seikilos)
- Bach, *Polonesa em fá maior*
- Petzold, *Minueto em sol* (os oito primeiros compassos: partitura que o Euterpes abria antes)
- Mozart, *Menuet KV 2*
- Beethoven, *Sonata para piano n.º 1, I. Allegro*
- Chopin, *Noturno op. 9 n.º 2*
- Debussy, *Clair de lune*
- Rachmaninoff, *Prelúdio op. 3 n.º 2*
- Beethoven, *Sinfonia n.º 5, I. Allegro con brio* e *Concerto para piano n.º 3, I. Allegro con
  brio*: movimentos iniciais completos, partituras integrais de doze e dezessete pautas, com
  instrumentos transpositores e um som para cada um, para experimentar layout e reprodução de uma
  orquestra. São tipografados a partir das fontes LilyPond do Mutopia Project, que o Euterpes abre
  como foram escritas.

Uma biblioteca criada por uma versão anterior recebe uma vez cada peça incluída nas versões mais
novas; uma peça que você remover não será adicionada de novo.

A configuração e a renderização do áudio acontecem em segundo plano, e a página informa enquanto
trabalham.

## Navegar e abrir

Abra **Biblioteca** (**Ctrl+5**). A **Busca** acima da árvore mantém as peças cujo título, compositor,
número de catálogo, ano, caráter, fonte ou pasta contenha todas as palavras digitadas; maiúsculas e
acentos não contam. A árvore reproduz exatamente as pastas da biblioteca: cada pasta é uma categoria
e cada peça uma folha. Os nomes das pastas ficam em kebab-case no disco e aparecem com iniciais
maiúsculas (`late-romantic` aparece como *Late Romantic*); uma peça mostra seu título. Clique em uma
para ver compositor, número de catálogo, ano, caráter, fonte e licença. Quando a pasta da peça contém
um PDF, suas páginas aparecem ao lado dos detalhes — as doze primeiras — para rolagem.

## Organizar

**Nova categoria…**, ao lado de *Adicionar uma peça…*, cria uma categoria. Clique com o botão direito
na árvore também para isso, e para **Renomear categoria…** e
**Remover categoria** (somente se vazia). Em uma peça, **Renomear peça…** dá um novo título, e sua
pasta e os arquivos nomeados a partir dela (`.ly`, `.pdf`, `.wav`, `.mid`) recebem o nome
correspondente; **Remover peça…** pergunta antes e então move a pasta para a lixeira, de onde pode
ser restaurada. **Mostrar na pasta** abre no gerenciador de arquivos a pasta da peça ou categoria.
Arraste uma peça ou categoria sobre outra categoria para movê-la para lá, ou sobre o espaço vazio
para levá-la ao nível superior. Cada ação também altera imediatamente as pastas no disco, de modo
que a pasta da biblioteca e a página nunca diferem. No sentido inverso também funciona: crie,
renomeie, mova ou exclua pastas no gerenciador de arquivos, ou edite o `metadata.json` de uma peça,
e a página mostra a alteração pouco depois. Uma biblioteca de versão anterior, com peças direto
sob a pasta de um período, é reorganizada por período e autor na próxima abertura; peças colocadas
em outros lugares permanecem ali.

**Abrir esta peça** abre a peça na página Escrever como uma partitura **nova, não salva**. Um
duplo clique na peça da árvore a abre imediatamente, sem passar pelo botão. A biblioteca nunca é
alterada pelo que você faz nessa cópia. Salve para manter suas edições (**Ctrl+S**).

## Adicionar uma peça

Pressione **Adicionar uma peça…** na página Biblioteca, ou **Ctrl+Shift+I**
(*Arquivo ▸ Adicionar à biblioteca…*), e escolha um arquivo: LilyPond, MusicXML, MEI, ABC, MIDI, LaTeX, uma
digitalização ou uma gravação (veja [Importar e exportar](import-export.md)). Um arquivo LilyPond
entra como está escrito, com as imagens próximas que ele cita. A partitura aberta não é alterada. O
Euterpes lê o arquivo e deduz título e compositor. Confira-os e preencha *Número de catálogo*, *Ano*,
*Caráter*, *Fonte*, *Licença* e *Pasta* (por exemplo, `romantic/chopin`), e confirme. O Euterpes então
cria PDF, MIDI e áudio da peça.

## O que fica no disco

Cada peça tem uma pasta com seu nome, contendo:

- a fonte LilyPond (`.ly`);
- seu arquivo MIDI;
- seu PDF com a partitura;
- seu áudio (WAV: uma peça que você adiciona toca no soundfont escolhido em Opções; as peças que
  vêm com o Euterpes, e o áudio renderizado de novo, usam o sintetizador interno);
- `metadata.json`.

As pastas acima da própria peça ficam para você organizar por compositor, período ou qualquer outro
critério, na profundidade desejada, pela página ou pelo gerenciador de arquivos. Uma pasta com
`metadata.json` é uma peça. Você pode copiar, fazer backup ou sincronizar a pasta da biblioteca como
qualquer outra.

Uma biblioteca cujo áudio foi criado por uma versão anterior tem o áudio renderizado de novo, uma
vez, em segundo plano.

As peças distribuídas com o Euterpes estão em domínio público ou sob licenças Creative Commons
Atribuição-CompartilhaIgual; cada uma mostra fonte e licença em seus detalhes.
