# Texto de la partitura

Una partitura es un archivo de texto LilyPond `.ly`. Euterpes usa ese texto como única copia de la partitura y lo lee en un modelo para dibujar, reproducir y editar en el pentagrama. Al guardar se escribe exactamente el texto que ves. Consulta [Escribir música](writing.md) para saber cómo editarlo.

Una partitura mínima:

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

El archivo incluido `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly` (*El epitafio de Seikilos*, con un dibujo sobre el nombre del compositor, una página de texto debajo de la música y su letra en griego y en letras latinas) es un ejemplo más amplio.

## Lo que se entiende

Euterpes lee la parte común de LilyPond, incluidas las diez piezas de la biblioteca:

- alturas relativas y absolutas, en cualquiera de los idiomas de nombres de notas de LilyPond (también elegidos con `\include "english.ly"`),
- acordes, ligaduras de prolongación y de expresión, quiálteras (también
  `\scaleDurations`), apoyaturas y varias voces y pentagramas (`\new Staff`,
  `\new PianoStaff`, `\parallelMusic`, `\change Staff`),
- claves, armaduras, compases, indicaciones de tempo y repeticiones,
- archivos junto a la partitura incluidos con `\include`, que se muestran y suenan; sus notas se
  cambian en su propio archivo,
- `\break`, `\pageBreak` y `\noBreak`, y `\autoBreaksOff` (también `\autoLineBreaksOff` y `\autoPageBreaksOff`), tras el cual las líneas y las páginas solo se cortan donde lo dice el archivo,
- el tamaño, el color y el estilo que pide un markup, y las órdenes de markup que un archivo define
  para sí sin Scheme,
- la hoja, el tamaño del pentagrama, los espacios, los números de página y el pie que fija `\paper`, y dónde está cada línea (`line-break-system-details`): su `Y-offset` se mide como lo mide LilyPond, desde lo alto del área de música de la página hasta lo alto de la tinta de la línea, haya lo que haya encima en la página, y `alignment-distances` separa sus pentagramas,
- un `\markup` de nivel superior antes de un `\score`, impreso sobre su música,
- dinámicas, articulaciones, calderones, trinos y demás ornamentos y marcas comunes,
- el pedal de resonancia (`\sustainOn`, `\sustainOff`), palabras en las notas (`^"dolce"`, `-\markup`),
- los nombres cortos que un archivo da a las marcas, leídos tal como los define: con `sn = \sustainOn`
  y `sf = \sustainOff`, `\sf` suelta el pedal en lugar de significar un sforzando,
- una imagen sobre el nombre del compositor: `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` en el `\header`, el PNG al lado de la partitura (16 es su altura en
  espacios de pentagrama), la imagen y el nombre centrados entre sí en el margen derecho; o
  sobre el título, como `dedication`; LilyPond 2.24 y posteriores también la imprimen,
- texto debajo de la música: cada `\markup` de nivel superior posterior es un párrafo, con espacio
  entre párrafos: `\justify-string` llena el ancho (Euterpes también sangra su primera
  línea; LilyPond no), `\wordwrap-string` lo deja sin justificar, `\fill-line` centra una línea,
  `\center-column { ... }` centra varias líneas mantenidas juntas, cada una en su propio `\italic`
  o `\bold`; `\with-url` crea un enlace que se abre con un clic,
- un prefacio: un `\bookpart` que solo contiene markups ocupa páginas propias, `\pageBreak` empieza la siguiente, con `\box \column` enmarcado y `\justify-line` repartido a lo ancho de su `line-width`,
- pentagramas ocultos mientras están vacíos, también en la primera línea, con
  `\with { \override VerticalAxisGroup.remove-first = ##t }`,
- el aspecto de los números de compás al principio de las líneas, en `\context { \Score … }`: `\omit BarNumber`, y `\override BarNumber` con `font-size`, `font-series`, `font-shape`, `self-alignment-X` y `padding`,
- el número de un compás donde no es el siguiente de la cuenta: `\set Score.currentBarNumber = #20`,
- un nombre del `\header` en varias líneas: `composer = \markup \right-column { "Franz Schubert" "(1797-1828)" }`, o `\column` o `\center-column`,
- los encabezados y pies de las páginas (`oddHeaderMarkup`, `oddFooterMarkup`): líneas en una `\column` tan separadas como dice su `baseline-skip`, `\pad-markup` para el espacio a su alrededor, `\hspace` antes de una línea, y `\if \on-first-page`, `\unless \on-first-page` o `\if \on-last-page`,
- el aspecto de la letra, en `\context { \Lyrics … }`: `\override LyricText` con `font-size`, `font-series` y `font-shape`, y `\override VerticalAxisGroup` con `nonstaff-relatedstaff-spacing.basic-distance` (del pentagrama a la primera estrofa), `nonstaff-unrelatedstaff-spacing.padding` (el espacio hasta el pentagrama bajo la letra) y `nonstaff-nonstaff-spacing.minimum-distance` (de estrofa a estrofa),
- dónde está una línea de dinámicas y reguladores, desde el centro del pentagrama: `\once \override DynamicLineSpanner.Y-offset = #-6`, y una dinámica movida de su nota: `-\tweak extra-offset #'(1.5 . 0)\f`,
- el tamaño de una indicación de tempo y dónde está: `\once \override Score.MetronomeMark.font-size` y `extra-offset`,
- a qué distancia de la clave están las armaduras, para toda la partitura: `\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`.

Sobre el pentagrama se dibujan ligaduras de expresión y de prolongación, articulaciones, calderones, trinos y dinámicas.

Lo que Euterpes no entiende permanece en el texto, nunca se elimina y se indica como problema: subrayado en el texto, explicado al pasar el ratón y contabilizado en la barra inferior. El resto de la partitura sigue mostrándose y reproduciéndose. Los elementos que el lector conserva pero no dibuja no se consideran problemas.

## Adiciones propias de Euterpes

Un archivo puede contener datos que solo lee Euterpes (por ejemplo, de dónde proviene una imagen), de dos
formas seguras para LilyPond:

- **campos `\header` personalizados**, cuyos nombres pueden llevar guiones (`euterpes-source = "..."`);
  LilyPond conserva los campos de cabecera desconocidos sin quejarse, y
- **funciones sin efecto con argumentos de cadena simple**, definidas en un bloque al principio del archivo
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) y llamadas en el nivel superior,
  dentro de la música o alrededor de ella (`\euterpes-note "from page 12 of the scan"`). El archivo se compila
  en cualquier LilyPond sin ningún include, y Euterpes conserva cada llamada y sus argumentos byte a byte.

Ambas se leen sin avisos: no son problemas, y no se pierde ninguna nota por ellas.

### Comandos silenciosos

Donde LilyPond no tiene una forma de escribir lo que una página necesita, lo dicen los comandos propios de Euterpes: funciones sin efecto que LilyPond ejecuta e ignora, y que el grabador de Euterpes sigue ([ADR 12](adr/012-silent-commands.md)). Un archivo que llama a uno lo define en un bloque que Euterpes escribe después de `\version`, entre `% euterpes-commands: begin` y `% euterpes-commands: end`. Sin el bloque LilyPond no podría ejecutar el archivo, así que `check` informa de una advertencia.

| Comando | Dice |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | Se escribe donde empieza el primer compás de una línea, como `line-break-system-details`: dónde empieza la barra que cierra cada compás de la línea, en espacios de pentagrama desde el extremo izquierdo de sus líneas (después de la sangría), un número por compás. Las notas de cada compás se reparten en su anchura, y la línea termina en el último número. |
| `\euterpes-places "x1 x2 \| x3 … xn"` | Se escribe junto a `\euterpes-bars`: dónde están las notas de la línea, compás por compás, con un signo de barra entre compases. Un número por cada momento del compás en que algo empieza en cualquier pentagrama: el centro de las cabezas de las notas, o del silencio, en los mismos espacios de pentagrama. Un compás sin números, o con otra cantidad que la de sus momentos (uno al que se añadió una nota), lo reparte Euterpes. |
| `\euterpes-space "n"` | Se escribe en el nivel superior, entre partituras y markups: `n` espacios de pentagrama más de sitio allí en la página de Euterpes, o menos si es negativo. La página de LilyPond no se mueve; `\vspace` mueve las dos. |

## Dos motores de grabado

El pentagrama que editas es el motor de grabado en vivo propio de Euterpes: rápido y suficiente para leer y editar. Para la página que imprimes, LilyPond dibuja mejor el mismo texto. Consulta [Grabado LilyPond](lilypond.md).

## Seguridad

El lector de Euterpes nunca ejecuta código Scheme. LilyPond sí lo ejecuta al dibujar, así que no dibujes con LilyPond una partitura de una fuente no fiable sin revisar su contenido. Consulta [Privacidad](privacy.md#seguridad-de-los-archivos-de-partituras).
