# Tutorial: seus primeiros 30 minutos

Um passeio prático. Cada passo diz o que fazer e o que você deve ver. Os passos *opcionais* precisam de um teclado MIDI, um microfone ou um instrumento; pule-os se não tiver.

Prefere um jogo? *Help ▸ Orpheus Prepares* ensina as mesmas habilidades como uma breve aventura.

## 1. Instalar e abrir a primeira partitura

1. Baixe o **Euterpes-Setup.exe** da [versão mais recente](https://github.com/DutraIRS/Euterpes/releases/latest) e execute-o.
2. Inicie o Euterpes.

**Você deve ver** a página Write com a *Song of Seikilos*, a canção completa mais antiga que se conhece: texto LilyPond à esquerda, pauta à direita. Se uma janela perguntar onde sua biblioteca deve ficar, aceite a sugestão por enquanto.

![A página Write](../../../website/assets/screenshots/write-light.png)

## 2. Ouvi-la

Pressione **Ctrl+Espaço** ou o botão verde Play, embaixo à esquerda.

**Você deve ver** um cursor percorrer a pauta enquanto a música toca. **Ctrl+Espaço** de novo pausa; **Ctrl+.** para e volta ao início.

Experimente a caixa **Tempo** ao lado de Play: 50 toca na metade da velocidade. A partitura não muda; só a reprodução fica mais lenta.

## 3. Marcar o tempo

Clique no botão **Metronome** da barra inferior. A página do metrônomo se abre; em *With the score*, marque **Click along with the music** e coloque **Count-in** em 1. Volte para **Write** e pressione Play.

**Você deve ouvir** primeiro um compasso de cliques e depois um clique a cada tempo, e ver um pequeno pêndulo oscilar ao lado do botão Metronome durante a reprodução.

## 4. Mudar uma nota no texto

1. No texto, ache uma nota como `d4` e mude para `e4`.
2. Pare de digitar por um instante.

**Você deve ver** a nota se mover na pauta. A partitura acompanha o texto um momento após a sua pausa.

## 5. Quebrar o texto e consertá-lo

Digite `zz4` em algum lugar entre as notas.

**Você deve ver** o disparate sublinhado no texto. Deixe o mouse sobre ele para ler o que está errado. A barra inferior conta os problemas; clique no seu sinal para ir ao próximo. Apague `zz4` e a linha some. Todo o resto continuou soando e sendo desenhado: o Euterpes guarda o que não sabe ler e avisa você.

## 6. Clicar numa nota

Clique numa cabeça de nota da pauta.

**Você deve ver** a nota destacada e o texto dela selecionado no editor. Funciona também ao contrário: mova o cursor do texto e a nota correspondente se acende.

## 7. Arrastar uma nota

Pressione uma cabeça de nota e arraste-a para cima ou para baixo.

**Você deve ver** um fantasma da nota andar pela pauta. Solte: o texto muda (outra letra ou outra oitava) e **Ctrl+Z** desfaz num só passo. Nenhuma outra nota do arquivo muda.

## 8. Usar a paleta

Clique numa nota e depois num símbolo da paleta acima da pauta: outro valor, uma pausa, um ponto, um sustenido, um staccato, *mf*. Ou arraste um símbolo sobre uma nota.

Com um valor escolhido, clique num lugar vazio da pauta para escrever uma nota ali.

**Você deve ver** o texto mudar de acordo. Experimente também o teclado: com uma nota selecionada, **Cima** e **Baixo** a movem um grau, **Ctrl+Cima** uma oitava, **3** a torna semínima, **.** acrescenta um ponto, **+** um sustenido, **Delete** a transforma em pausa. As letras **A** a **G** acrescentam uma nota depois dela. Veja [Escrever música](writing.md).

## 9. Selecionar, copiar e transpor

1. Arraste um retângulo sobre várias notas. (Shift ou Ctrl e clique adiciona ou tira uma; **Ctrl+A** seleciona tudo.)
2. Pressione **Ctrl+C**, clique numa nota mais adiante e pressione **Ctrl+V**.
3. Escolha *Edit ▸ Transpose…*, depois *By an interval*, *Up*, *Major second* e aplique a *The selected notes*.

**Você deve ver** a cópia colada depois da nota clicada e as notas selecionadas um tom mais agudas. Cada ação é um passo para Desfazer.

## 10. Ocultar o texto

Pressione **Ctrl+T** ou o primeiro botão da barra de ferramentas.

**Você deve ver** o texto deslizar para a esquerda e a partitura ocupar a página toda. **Ctrl+T** de novo o traz de volta como você o deixou.

## 11. Salvar e exportar

Pressione **Ctrl+S** e dê um nome à partitura. Depois clique em **Export** na barra de ferramentas.

**Você deve ver** um menu: PDF, PNG, SVG, MIDI, WAV, MP3, MusicXML e uma cópia como LilyPond. Escolha *Export as PDF* e abra o arquivo.

## 12. Praticar

Abra **Practice** (**Ctrl+2**). Escolha sua parte, por exemplo *Right hand*, deixe a entrada em *On-screen and computer keys* e pressione **Start practicing**.

![A página Practice](../../../website/assets/screenshots/practice-light.png)

Toque a nota destacada no teclado da tela (ou na fileira A, S, D, F… do computador). Em *Wait for me*, a música espera até você tocar a nota certa.

**Você deve ver** a música parar em cada nota e seguir quando você a toca. Ao terminar, um resumo mostra quantas notas você acertou e quantas foram no tempo. Com um teclado MIDI, escolha-o em *You play on*.

## 13. Repetir um compasso difícil

Segure **Alt** e arraste sobre dois ou três compassos da partitura, depois pressione o botão Loop da barra inferior. Marque *Start slower, then speed up* para começar a 60 por cento e ganhar 10 por cento a cada volta.

**Você deve ver** os compassos sombreados e a música voltar ao início deles a cada vez. Veja [Praticar](practice.md).

## 14. Afinar um instrumento (opcional)

Abra **Tuner** (**Ctrl+3**). Escolha um instrumento, por exemplo *Violin*, e pressione **Play tone** para ouvir a nota de uma corda. Ou pressione **Listen** e toque uma corda.

![A página Tuner](../../../website/assets/screenshots/tuner-light.png)

**Você deve ver** um ponteiro que se centraliza quando a corda está afinada, com o nome da nota e os cents acima ou abaixo.

## 15. Dar uma olhada

- **Metronome** (**Ctrl+4**): um clique independente com tap tempo.
- **Composition** (**Ctrl+5**): adicione uma pauta para flauta, violoncelo e mais.
- **Library** (**Ctrl+6**): as peças que você guarda. *Open to practice* abre uma.
- *View ▸ Theme*: experimente Dark ou Sepia.

## E agora?

- [Escrever música](writing.md), para tudo o que o editor de pauta faz.
- [Importar e exportar](import-export.md), para trazer um arquivo MusicXML ou MIDI.
- [Atalhos de teclado](keyboard-shortcuts.md).
