# Gerar a partitura com o LilyPond

O Euterpes desenha sua partitura ao vivo, enquanto você digita. Para a página impressa, ele também
pode entregar a partitura ao [LilyPond](https://lilypond.org), o programa de gravura musical para o
qual as partituras nesse formato foram feitas. O LilyPond é **opcional**: o Euterpes nunca o baixa nem o instala, e tudo mais funciona sem
ele.

## O que você obtém

Quando o Euterpes encontra o LilyPond, o menu **Exportar** ganha quatro entradas:

- **Exportar como PDF com o LilyPond** e o mesmo em **PNG** e **SVG**.
- **Visualização de impressão com o LilyPond**: as páginas em uma janela com rolagem. Aumente ou
  diminua o zoom, ou ajuste à largura. Clique perto de uma nota e o editor pula para onde ela está
  escrita. (O LilyPond liga notas ao texto; o Euterpes encontra o vínculo mais próximo do clique,
  então clique perto da cabeça da nota.)

Gerar a partitura leva de segundos a um minuto e acontece em segundo plano. Um arquivo é salvo
somente onde você escolheu. Uma imagem de várias páginas é salva como `name-1.png`, `name-2.png` e assim
por diante.

Se o LilyPond rejeitar a partitura, uma janela mostra o que ele informou, com as linhas indicadas.
**Ir para a linha** seleciona esse local no texto.

Sem o LilyPond, as entradas ficam ocultas. A exportação própria para PDF, PNG e SVG está sempre
presente.

Um arquivo gerado pelo LilyPond mantém uma cópia da partitura dentro dele, como as exportações
próprias do Euterpes, e pode ser aberto aqui de novo sem perdas; veja [Uma cópia da partitura em
cada arquivo](import-export.md#uma-copia-da-partitura-em-cada-arquivo).

## Informar ao Euterpes onde ele está

O Euterpes procura, nesta ordem: no local escolhido em **Opções**, no seu `PATH`, nas pastas comuns
de instalação do Windows (`Program Files\LilyPond*` e `Programs\LilyPond*` dentro da pasta local de
dados do aplicativo) e por `lilypond.exe` em uma pasta escolhida. A parte **LilyPond** de *Opções ▸ Som* mostra se ele
foi encontrado e onde, permite escolher o arquivo ou a pasta e oferece **Procurar de novo** depois
da instalação. Se você escolher um local onde não houver nada, o Euterpes não usa silenciosamente
outro programa.

Na linha de comando: `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`.

## Segurança

O LilyPond executa uma partitura como um programa: arquivos podem usar `\include` para incluir
outros arquivos e conter código Scheme (`#( ... )`). Por isso, o Euterpes:

- pede confirmação antes de gerar uma partitura que contenha `\include` ou Scheme, para que uma
  partitura baixada não execute código sem aviso. Diga sim somente para partituras que você escreveu
  ou em que confia: o código é executado com o mesmo acesso ao computador que você tem;
- executa o LilyPond sem um shell, com limite de tempo (o programa é encerrado se demorar demais),
  em uma pasta temporária sempre removida depois e com a partitura passada como arquivo nessa pasta.

O LilyPond não tem mais um modo seguro: os desenvolvedores o removeram na versão 2.23.12 por ser
impossível torná-lo seguro, e versões posteriores dão erro quando recebem essa opção. O Euterpes
pede o modo seguro (`-dsafe`) apenas de uma versão mais antiga do LilyPond que ainda o ofereça.

Nada é enviado a lugar algum.

## Limites

- Apontar e clicar usa os links que o LilyPond escreve nas páginas SVG. Partituras com
  `\pointAndClickOff` não fornecem links, e nesse caso a visualização mostra apenas as páginas.
- A visualização é uma imagem fixa do momento: altere o texto e abra-a de novo.
