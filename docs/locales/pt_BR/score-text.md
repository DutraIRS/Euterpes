# Texto da partitura

Uma partitura é um arquivo de texto LilyPond `.ly`. O Euterpes usa esse texto como única cópia da
partitura e o lê num modelo para desenhar, tocar e editar na pauta. Salvar escreve exatamente o texto
exibido. Veja [Escrever música](writing.md) para editá-lo.

Uma partitura mínima:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

A peça incluída `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly` (*O Epitáfio de
Seikilos*, com desenho sobre o nome do compositor, página de palavras sob a música e a letra em
alfabeto grego e em letras latinas) é um exemplo maior.

## O que é entendido

O Euterpes lê a parte comum do LilyPond, inclusive as dez peças da biblioteca:

- alturas relativas e absolutas em qualquer idioma de nomes de nota do LilyPond (também escolhido
  com `\include "english.ly"`);
- acordes, ligaduras, ligaduras de expressão, quiálteras (também `\scaleDurations`), apojaturas e várias vozes e pautas
  (`\new Staff`, `\new PianoStaff`, `\parallelMusic`, `\change Staff`);
- claves, tonalidades, fórmulas de compasso, indicações de andamento e repetições;
- arquivos ao lado da partitura incluídos com `\include`, mostrados e tocados; suas notas são
  alteradas no próprio arquivo;
- `\break` e `\pageBreak`;
- o tamanho, a cor e o estilo que um markup pede, e os comandos de markup que um arquivo define
  para si sem Scheme;
- a folha, o tamanho da pauta, os espaçamentos, os números de página e o rodapé que o `\paper`
  define;
- um `\markup` de nível superior antes de um `\score`, impresso acima da sua música;
- dinâmicas, articulações, fermatas, trinados e outros ornamentos e sinais comuns;
- pedal de sustentação (`\sustainOn`, `\sustainOff`) e palavras nas notas (`^"dolce"`, `-\markup`);
- os nomes curtos que um arquivo dá às marcas, lidos como o arquivo os define: com `sn = \sustainOn`
  e `sf = \sustainOff`, `\sf` solta o pedal em vez de significar um sforzando;
- imagem sobre o nome do compositor: `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` no `\header`, com o PNG ao lado da partitura (16 é sua altura em espaços
  de pauta), imagem e nome centrados um sobre o outro na margem direita; ou sobre o título, como
  `dedication`. O LilyPond 2.24 ou posterior também a imprime;
- palavras sob a música: cada `\markup` de nível superior depois dela é um parágrafo, com espaço
  entre parágrafos. `\justify-string` preenche a largura (o Euterpes também recua sua primeira
  linha; o LilyPond não), `\wordwrap-string` deixa margem irregular, `\fill-line` centraliza uma
  linha, `\center-column { ... }` centraliza várias linhas juntas, cada uma em seu próprio
  `\italic` ou `\bold`, e `\with-url` cria link que abre com clique;
- pautas vazias ocultas, também na primeira linha, com
  `\with { \override VerticalAxisGroup.remove-first = ##t }`.

Ligaduras de expressão, ligaduras, articulações, fermatas, trinados e dinâmicas são desenhados na
pauta.

O que o Euterpes não entende permanece no texto, nunca é apagado e é listado como problema:
sublinhado, explicado ao passar o mouse e contado na barra inferior. O restante da partitura ainda
aparece e toca. O que o leitor preserva, mas não desenha, não é problema.

## Acréscimos próprios do Euterpes

Um arquivo pode carregar dados lidos apenas pelo Euterpes (por exemplo, a origem de uma imagem), de
duas formas seguras para o LilyPond:

- **campos personalizados no `\header`**, com nomes que podem conter hífen
  (`euterpes-source = "..."`); o LilyPond preserva campos desconhecidos sem reclamar; e
- **funções sem efeito com argumentos de string simples**, definidas num bloco no topo do arquivo
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) e chamadas no nível superior,
  dentro da música ou ao redor dela (`\euterpes-note "from page 12 of the scan"`). O arquivo
  compila em qualquer LilyPond sem inclusão, e o Euterpes mantém cada chamada e argumento byte por
  byte.

Ambas são lidas silenciosamente: não são problemas e nenhuma nota é perdida.

## Dois motores de notação

A pauta editada usa o motor de notação ao vivo próprio do Euterpes: rápido e suficiente para leitura
e edição. Para a página impressa, o LilyPond gera uma partitura melhor a partir do mesmo texto. Veja
[Gerar a partitura com o LilyPond](lilypond.md).

## Segurança

O leitor do Euterpes nunca executa código Scheme. O LilyPond executa ao gerar a partitura, então não
gere uma partitura de fonte não confiável sem ter lido seu conteúdo. Veja
[Privacidade](privacy.md#seguranca-dos-arquivos-de-partitura).
