# Importar e exportar

## Importar

*Arquivo ▸ Importar…* (**Ctrl+I**) ou **Importar** na barra de ferramentas. O resultado abre como uma
**nova partitura, não salva**, em texto LilyPond. Salve-a para mantê-la. Se a partitura aberta tiver
alterações não salvas, o Euterpes pergunta primeiro.

Também é possível arrastar um arquivo do Explorador de Arquivos ou de um gerenciador de arquivos
para a janela: um arquivo LilyPond é aberto, e qualquer outro arquivo da tabela abaixo é importado.

| Você traz | Tipos de arquivo | Observações |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (comprimido) | Leitura direta. |
| MEI | `.mei`, ou `.xml` | Pautas, notas, acordes, pausas, acidentes, ligaduras, ligaduras de expressão, quiálteras, tonalidades, claves, fórmulas de compasso, andamento, dinâmicas, reguladores, articulações, palavras, letras, repetições e casas. Cada `mdiv` é uma peça própria. |
| ABC | `.abc` | Cada melodia de um cancioneiro: títulos, compositor, fórmula de compasso, unidade de duração, andamento, tonalidade e modo, notas, ritmo pontuado (*broken rhythm*), acordes, ligaduras, ligaduras de expressão, quiálteras, apojaturas, ornamentos, repetições com casas numeradas, letras (`w:`) e vozes (`V:`), cada voz numa pauta própria. Cifras e sobreposições de voz (`&`) ficam de fora. Se o arquivo tiver várias melodias, o Euterpes pergunta *Qual?* |
| MIDI | `.mid`, `.midi` | Escrito em notação por quantização em grade: acordes, pausas e ligaduras entre compassos. |
| LilyPond | `.ly`, `.ily` | O texto próprio do arquivo, inalterado. Deve ser UTF-8. |
| LaTeX | `.tex`, `.lytex` | O LilyPond dentro do documento. Com várias peças, o Euterpes pergunta *Qual?* |
| Um PDF feito por um programa de música | `.pdf` | Lido a partir de seus próprios sinais, em segundos, quando foi feito pelo LilyPond, pelo Sibelius ou pelo Euterpes. Um PDF que imprime várias partes uma após a outra, cada uma sob o título, pergunta *Qual?* Os outros são lidos como digitalizações. |
| Digitalização ou imagem de música impressa | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Lida pelo [homr](https://github.com/liebharc/homr). |
| Gravação | `.wav`, `.mp3`, `.flac`, `.ogg` | Uma voz escrita; veja [Gravações](#gravacoes-experimental). |

Um arquivo exportado pode carregar o texto da partitura para reabri-la: veja [Uma cópia da
partitura em cada arquivo](#uma-copia-da-partitura-em-cada-arquivo). Anotações separadas não são
incluídas nessa cópia.

### Digitalizações e homr (experimental)

Música impressa é lida pelo **homr**, programa livre (AGPL) incluído com o Euterpes junto aos
modelos com que ele lê: nada precisa ser instalado ou enviado. Ele lê as notas e os sinais.
Um leitor de texto que vem junto (RapidOCR, Apache 2.0, com os próprios modelos; também sem nada
a instalar ou enviar) lê as palavras acima da primeira pauta da primeira página: o título, o
compositor, um número de catálogo, um subtítulo e a indicação de andamento (*Allegretto*). Em
cada página, ele lê também as palavras escritas acima, abaixo e entre as pautas (*dolce*, *cresc.*,
*poco rit.*, *a tempo*) e põe cada uma na nota em que começa. O Euterpes também encontra os
reguladores, de crescendo e de decrescendo, e põe cada um da nota em que começa até a nota em que
termina, mesmo quando passa para a linha seguinte. Lê também o pedal de sustentação: *Ped.* onde ele desce e a estrela onde ele sobe. Lê também o dedilhado, os algarismos postos acima e abaixo das notas, e dá cada um à sua nota, acima ou abaixo dela; um número de compasso ou de página não é tomado por dedilhado. As frases impressas sob a música, suas notas de rodapé, são postas depois dela como texto, e uma instrução impressa acima da primeira pauta, antes dela: ambas são blocos `\markup` no arquivo, fora do `\score`, como o LilyPond os imprime. O rodapé da página, a linha de copyright e o número de chapa, é deixado de fora. Uma página de um método que termina um exercício e começa o seguinte é lida como duas partituras, uma após a outra no arquivo como um livro as imprime, com o número do novo exercício e sua instrução entre elas como blocos `\markup`, o número em negrito e centralizado, a instrução justificada; a segunda partitura leva a armadura, o compasso e as claves em vigor, e sua primeira linha fica onde a página a tem. As linhas da página são mantidas: cada linha de música depois da primeira começa com um `\break`, e cada página depois da primeira com um `\pageBreak`, de modo que a partitura é disposta como a página era. Os tipos de barra de compasso também são lidos da página: uma barra dupla, uma barra final e as barras de uma repetição com seus pontos, cada uma escrita onde um compasso termina nela; o homr lê as repetições e perde a maioria das barras duplas. O layout da página também é lido: a folha e o tamanho da pauta a partir da resolução da imagem (as páginas de um PDF são desenhadas a 300 dpi; uma imagem sua diz a resolução em seu arquivo, ou não tem nenhuma, e então só as distâncias na página são mantidas), as margens a partir das pautas, onde fica cada linha (`line-break-system-details`, com a distância entre as pautas de uma linha) e onde ficam suas barras de compasso (`\euterpes-bars`, veja [score-text.md](score-text.md)), para que a partitura convertida seja gravada como a página era. A letra e os nomes dos instrumentos não são lidos de uma imagem. (A partir do
código-fonte, `python tools/fetch_engines.py` busca os modelos.)

Uma janela mostra o andamento da leitura. **Continuar em segundo plano** a move para a barra
inferior, onde você pode pará-la e onde **Abrir** espera quando terminar: sua partitura aberta nunca
é substituída sem pedir. Uma página leva de quinze a trinta segundos.

De um PDF com palavras em texto, título, subtítulo, compositor e número de catálogo também são
lidos, e uma linha tracejada de *cresc.* ou *dim.* reconhecida como sinais de tenuto é restaurada.
Uma parte nomeada para violão recebe clave de sol com um pequeno 8, pois a música de violão
soa uma oitava abaixo do que está escrito.

Quando uma página foi lida, o Euterpes nomeia os compassos a comparar com ela: aqueles em que uma pauta tem um momento sem nota nem pausa, o que uma página impressa nunca deixa, e aqueles que contêm mais do que a fórmula de compasso diz. Algo neles provavelmente foi lido errado; um compasso que não é nomeado ainda pode conter um erro.

O mesmo aviso na barra inferior nomeia as páginas que deram menos do que contêm: *Nenhuma música foi lida na página 2 de piece.pdf.* para uma página deixada de fora, e *A página 2 de piece.pdf foi lida só em parte: algumas de suas palavras ou sinais podem estar faltando.* para uma página em que um leitor de suas palavras ou sinais falhou.

Um PDF é lido página por página, e as páginas lidas são unidas: uma página em que o homr não
encontra música, como uma folha de rosto, fica de fora, e as outras são mantidas. Pontos de staccato são mantidos, exceto um ponto
solto em qualquer das pontas de uma ligadura de expressão, que é a ponta da ligadura lida por engano como ponto; uma fermata sob uma nota continua sendo uma fermata.

O reconhecimento nunca é perfeito, principalmente em páginas orquestrais completas. Cada compasso
fica limitado à fórmula de compasso, então um valor lido errado estraga apenas seu compasso: o que
ultrapassa é omitido e o que falta vira pausa. Quando a maioria dos compassos de uma seção soma outra fórmula que não a lida, essa é a adotada; uma página impressa sem barras de compasso mantém inteira cada linha impressa, sem barras nem fórmulas de compasso. Compare o resultado com a página, corrija no texto o
que estiver errado (veja [Escrever música](writing.md)) e toque para ouvir os erros.

### Gravações (experimental)

O Euterpes ouve a gravação, como o afinador ouve o microfone, e escreve a voz ouvida: altura,
início e duração de cada nota. O andamento é encontrado pelas posições das notas; a tonalidade, pelas
notas; os compassos ficam em 3/4 quando notas longas e fortes caem a cada terceiro tempo, caso
contrário em 4/4, contados da primeira nota (uma peça que comece em anacruse precisa ter os compassos
movidos). Uma nota atacada novamente se distingue de uma sustentada pelo ataque. Funciona melhor com
um instrumento ou cantor por vez; acordes e vários instrumentos simultâneos viram uma única linha.
Os primeiros vinte minutos são transcritos. O trabalho ocorre neste computador, na mesma janela de
uma digitalização: ela mostra quanto já foi ouvido, **Continuar em segundo plano** passa o trabalho
para a barra inferior e **Cancelar** o interrompe. MP3, FLAC e Ogg são decodificados pelo
miniaudio distribuído com o programa (MIT).

### Gravar em notação

Você também pode tocar uma peça para ser anotada. Veja [Gravar em notação](recording.md).

## Exportar

Clique em **Exportar** na barra de ferramentas ou abra *Arquivo ▸ Exportar*. O Euterpes só salva o
arquivo onde você escolher.

| Item do menu | Você obtém |
|---|---|
| Exportar como PDF | A partitura, desenhada pelo motor de notação do próprio Euterpes na folha definida pelo `\paper` do arquivo ou, sem isso, no papel escolhido em Opções. |
| Exportar como imagem PNG | A mesma coisa, em imagem. |
| Exportar como imagem JPEG | A mesma coisa, em JPEG. |
| Exportar como imagem SVG | A mesma coisa, em desenho escalável. |
| Exportar como MIDI | A execução em Standard MIDI File, com indicações de andamento e fórmulas de compasso, para outro programa (ou o Euterpes importando de volta) encontrar a métrica e as durações escritas. |
| Exportar como WAV | A execução em áudio de 16 bits. |
| Exportar como FLAC | As mesmas amostras, comprimidas sem perdas a cerca de metade do espaço, pelo codificador do próprio programa. |
| Exportar como MP3 | A execução em MP3 mono de 192 kbit/s a 44,1 kHz. |
| Exportar como Ogg Vorbis | A execução em Ogg Vorbis, um formato pequeno e aberto que players livres leem, com cerca de um sexto do tamanho do WAV. |
| Exportar como MusicXML | A partitura para outros programas de notação. |
| Salvar uma cópia como LilyPond | O texto como está. |

Com o LilyPond instalado, também há *Exportar como PDF/PNG/SVG com o LilyPond* e visualização de
impressão. Veja [Gerar a partitura com o LilyPond](lilypond.md).

De um arquivo com várias partituras (`\book`), o aplicativo mostra e exporta a primeira; o
[`euterpes-cli export`](command-line.md) imprime todas em um PDF.

As exportações comuns em PDF, PNG, JPEG e SVG incluem anotações visíveis. As exportações e a
visualização pelo LilyPond não incluem; o Euterpes avisa antes de deixar as anotações de fora.
Outros formatos e a cópia da partitura embutida não preservam anotações. Mantenha o arquivo auxiliar
`.annotations.json` da partitura para poder editá-las novamente. No Android, o aviso também
distingue anotações visíveis de editáveis; ele pode ser desativado nas opções de exportação.

### Áudio

WAV, FLAC, MP3 e Ogg Vorbis são renderizados em segundo plano, com indicação de progresso, usando o
sintetizador interno ou o [soundfont](playback.md#seu-proprio-soundfont) escolhido. O FLAC é escrito
pelo próprio programa (só numpy, mono de 16 bits, as amostras exatamente como o WAV as guarda). MP3
é codificado pelo LAME via `lameenc`, e Ogg Vorbis pelo libsndfile via `soundfile`; ambos são
distribuídos com o programa (LGPL, listados em `THIRD_PARTY_NOTICES.md`), e, se um deles faltar, o
item do menu informa.

### MusicXML

A exportação preserva notas, ligaduras, acordes, quiálteras, apojaturas, vozes, pautas de piano,
tonalidades, claves, fórmulas de compasso, andamento, dinâmicas, reguladores, articulações, ligaduras de expressão,
letras, palavras nas notas, pedal de sustentação, barras de compasso, repetições com casas, nomes
das pautas e todos os campos de cabeçalho. Palavras sob a música (parágrafos `\markup`) e imagens
não cabem no MusicXML. Quando o Euterpes lê de volta, notas e sinais voltam como escritos: dinâmica
ou regulador numa pausa espaçadora (`s`, como pianistas escrevem entre as notas) volta na espaçadora,
e as apojaturas mantêm os seus. Repetições voltam como `\repeat volta` com finais `\alternative` e tocam
como escritas. Vindo de outro programa, um sinal onde nenhuma nota começa é posto numa pausa
espaçadora.

MIDI guarda notas, andamento, métrica, tonalidade, título, instrumento e som de cada pauta
(`midiInstrument`) e letras; não guarda ligaduras de expressão, claves, quiálteras, apojaturas nem
como as notas são grafadas.

### O que cada formato guarda

Antes de escrever um formato que não guarde toda a partitura, o Euterpes lista o que perderia nesta
partitura: palavras sob a música no MusicXML, ligaduras e claves no MIDI, tudo escrito numa gravação.
Pressione **Exportar** para continuar ou **Cancelar**. Marque *Não avisar de novo* para parar com a
lista; *Opções ▸ Geral ▸ Avisar o que um formato não guarda antes de exportar* a traz de volta.

### Uma cópia da partitura em cada arquivo

Cada arquivo exportado pelo Euterpes também carrega o texto LilyPond da partitura, onde o formato
guarda dados privados ignorados por outros programas: um anexo `score.ly` no PDF (leitores de PDF
podem salvá-lo), um bloco de texto no PNG, comentários no JPEG, MusicXML e SVG, uma faixa extra no
MIDI, um bloco no WAV, um comentário no FLAC e no Ogg Vorbis e uma marca no MP3. Importe esse arquivo e recupere a partitura exatamente,
inclusive comentários, mesmo após uma cadeia de formatos (MIDI exportado, aberto, exportado como MP3
e reaberto).

No Android, as exportações em PDF não carregam o texto da partitura embutido. Em nenhuma plataforma
a cópia embutida contém anotações.

A cópia contém a impressão digital do restante do arquivo. Se outro programa o alterar, a cópia
deixa de corresponder e o Euterpes lê o arquivo normalmente, para que uma edição externa nunca seja
desfeita. Qualquer destinatário recebe também a cópia; desative em *Opções ▸ Geral ▸ Guardar uma cópia
da partitura dentro dos arquivos exportados* ou com `--no-copy` na linha de comando.

### A partir de scripts

As mesmas exportações e importações funcionam sem janela: veja [Linha de comando](command-line.md).
