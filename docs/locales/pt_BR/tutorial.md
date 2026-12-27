# Tutorial: seus primeiros 30 minutos

Um passeio prático. Cada etapa diz o que fazer e o que você deve ver. Etapas *opcionais* precisam de
teclado MIDI, microfone ou instrumento; pule-as se não tiver.

Prefere um jogo? *Ajuda ▸ A Jornada de Orfeu* ensina as mesmas habilidades numa breve aventura.

## 1. Instalar e abrir a primeira partitura

1. Baixe o **Euterpes-Setup.exe** da [versão mais recente](https://github.com/DutraIRS/Euterpes/releases/latest) e execute-o. No Linux, pegue um dos pacotes para Linux na mesma página; veja [Primeiros passos](getting-started.md#instalar).
2. Inicie o Euterpes.

**Você deve ver** a página Escrever com o *Epitáfio de Seikilos*, a mais antiga canção completa
conhecida: texto LilyPond à esquerda e pauta à direita. Se uma janela perguntar onde a biblioteca
deve ficar, aceite a sugestão por enquanto.

![A página Escrever](../../../website/assets/screenshots/write-light.png)

## 2. Tocar

Pressione **Ctrl+Espaço** ou o botão verde Tocar, embaixo à esquerda.

**Você deve ver** um cursor percorrer a pauta enquanto a música soa. Pressione **Ctrl+Espaço** de
novo para pausar e **Ctrl+.** para parar e voltar ao início. Enquanto você trabalha na partitura, a
tecla **Espaço** sozinha faz o mesmo.

Experimente a caixa **Andamento** ao lado de Tocar: 50 toca à metade da velocidade. A partitura
não muda; só a reprodução fica mais lenta.

## 3. Marcar o tempo

Clique no botão **Metrônomo** da barra inferior: ele começa a marcar. Pressione Tocar: agora ele
marca junto com a música. Clique de novo para parar. A pequena seta abre a página Metrônomo e define
a contagem.

**Você deve ver** um pêndulo pequeno oscilar no botão Metrônomo enquanto marca, e ouvir um clique em
cada tempo, com acento no primeiro de cada compasso.

## 4. Alterar uma nota no texto

1. No texto, encontre uma nota como `d4` e troque por `e4`.
2. Pare de digitar por um instante.

**Você deve ver** a nota se mover na pauta. A partitura acompanha o texto logo depois da pausa.

## 5. Quebrar o texto e consertá-lo

Digite `zz4` entre as notas.

**Você deve ver** o trecho inválido sublinhado. Passe o mouse sobre ele para ler o que está errado. A
barra inferior conta os problemas; clique no sinal para ir ao próximo. Apague `zz4` e o sublinhado
desaparece. Todo o resto continua tocando e sendo desenhado: o Euterpes preserva o que não consegue
ler e avisa você.

## 6. Clicar numa nota

Uma peça abre em **Ler** (**Exibir**, o olho no grupo *Mouse* da aba Escrever), e um clique numa
nota apenas define onde a reprodução começa, para que nada seja alterado por acidente. Pressione
**E**, ou **Editar**, o lápis logo abaixo, para passar a **Editar**. Depois, clique numa cabeça de nota na pauta.

**Você deve ver** a nota destacada e seu texto selecionado. Ao contrário também funciona: mova o
cursor do texto e a nota correspondente se acende.

## 7. Arrastar uma nota

Em Editar, escolha **Mover**, a mão na aba Escrever. Pressione uma cabeça de nota e arraste para
cima ou para baixo.

**Você deve ver** uma sombra da nota subir ou descer pela pauta, grau a grau. Solte: o texto muda (letra ou oitava
diferente), e **Ctrl+Z** o restaura de uma vez. Nenhuma outra nota muda.

## 8. Usar a paleta

Clique num símbolo da faixa acima da pauta para ativá-lo: outro valor (na aba Notas), pausa, ponto,
sustenido, staccato (Marcas), *mf*. Ele permanece pressionado, o ponteiro o leva sobre a partitura, e a
barra inferior informa o que está ativo. Depois, clique em cada nota à qual ele se aplica, ou
arraste o símbolo até uma nota. O mesmo símbolo de novo, **Esc** ou um clique com o botão direito
o desativa. Sem nada em mãos, um clique com o botão direito abre um menu do que pode ser feito ali.

Com um valor ativo, clique num espaço vazio da pauta para escrever uma nota.

**Você deve ver** o texto acompanhar. Teste o teclado: com nota selecionada, **Acima** e **Abaixo**
movem um grau, **Ctrl+Acima** uma oitava, **3** define semínima, **.** acrescenta ponto, **+**
sustenido e **Del** vira pausa. As letras **A** a **D**, **F** e **G** acrescentam nota depois
(**E** alterna entre Ler e Editar). Veja [Escrever
música](writing.md).

## 9. Selecionar, copiar e transpor

1. Arraste um retângulo sobre várias notas. (Shift ou Ctrl e clique acrescenta ou remove; **Ctrl+A**
   seleciona todas.)
2. Pressione **Ctrl+C**, clique numa nota adiante e pressione **Ctrl+V**.
3. Escolha *Editar ▸ Transpor…*, depois *Por um intervalo*, *Para cima*, *Segunda maior*, e aplique
   em *As notas selecionadas*.

**Você deve ver** a cópia colada depois da nota clicada e as notas selecionadas um tom acima. Cada
ação é um passo para Desfazer.

## 10. Ocultar o texto

Pressione **Ctrl+T**, clique na aba da divisão entre o texto e a partitura, ou pressione **Texto**
na aba Exibir.

**Você deve ver** o texto deslizar à esquerda e a partitura ocupar a página. Pressione **Ctrl+T** de novo
para trazê-lo de volta como você o deixou.

## 11. Salvar e exportar

Pressione **Ctrl+S** e dê nome à partitura. Depois, clique em **Exportar**, na ponta direita da faixa.

**Você deve ver** um menu: PDF, PNG, JPEG, SVG, MIDI, WAV, FLAC, MP3, Ogg Vorbis, MusicXML e cópia
LilyPond. Escolha
*Exportar como PDF* e abra o arquivo.

## 12. Praticar

Abra **Praticar** (**Ctrl+2**). Na faixa, escolha sua parte, por exemplo *Mão direita*, mantenha **Configuração** em
*Teclas na tela e no computador* e pressione **Começar a praticar**.

![A página Praticar](../../../website/assets/screenshots/practice-light.png)

Toque a nota destacada nas teclas da tela (ou na fileira A, S, D, F… do computador). Em *Esperar por
mim*, a música espera a nota certa.

**Você deve ver** a música parar em cada nota e continuar quando você acertar. Ao terminar, um resumo
mostra quantas notas encontrou e quantas no tempo. Com teclado MIDI, pressione
**Configuração** e escolha-o em *Entrada*.

## 13. Repetir um compasso difícil

Segure **Alt** e arraste por dois ou três compassos, depois pressione Repetir na barra inferior.
Marque *Começar devagar e acelerar* para iniciar em 60% e ganhar 10% por volta.

**Você deve ver** os compassos sombreados e a música voltar ao início deles a cada vez. Veja
[Praticar](practice.md).

## 14. Afinar um instrumento (opcional)

Abra **Afinador** (**Ctrl+3**). Escolha um instrumento, por exemplo *Violino*, e pressione **Tom longo**
para ouvir a nota de uma corda. Ou pressione **Escutar** e toque a corda.

![A página Afinador](../../../website/assets/screenshots/tuner-light.png)

**Você deve ver** um ponteiro centralizar quando a corda estiver afinada, com o nome da nota e os
cents acima ou abaixo.

## 15. Explorar

- **Metrônomo** (**Ctrl+4**): clique independente, com **Bater** para marcar o andamento.
- **Biblioteca** (**Ctrl+5**): as peças guardadas. *Abrir esta peça* abre uma.
- **Ritmo**, **Leitura à primeira vista** e **Ditado**, as abas ao lado de Praticar na página
  Praticar: toque um ritmo no tempo, toque alguns compassos à primeira vista ou escreva uma melodia
  que você ouve. Veja [Praticar](practice.md).
- *Exibir ▸ Tema do programa*: experimente Escuro ou Sépia.

## E depois?

- [Escrever música](writing.md) para tudo que o editor de pauta faz.
- [Importar e exportar](import-export.md) para trazer MusicXML ou MIDI.
- [Atalhos de teclado](keyboard-shortcuts.md).
