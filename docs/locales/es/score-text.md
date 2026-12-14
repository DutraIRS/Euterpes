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
- `\break` y `\pageBreak`,
- el tamaño, el color y el estilo que pide un markup, y las órdenes de markup que un archivo define
  para sí sin Scheme,
- la hoja, el tamaño del pentagrama, los espacios, los números de página y el pie que fija `\paper`,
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
- pentagramas ocultos mientras están vacíos, también en la primera línea, con
  `\with { \override VerticalAxisGroup.remove-first = ##t }`.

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

## Dos motores de grabado

El pentagrama que editas es el motor de grabado en vivo propio de Euterpes: rápido y suficiente para leer y editar. Para la página que imprimes, LilyPond dibuja mejor el mismo texto. Consulta [Grabado LilyPond](lilypond.md).

## Seguridad

El lector de Euterpes nunca ejecuta código Scheme. LilyPond sí lo ejecuta al dibujar, así que no dibujes con LilyPond una partitura de una fuente no fiable sin revisar su contenido. Consulta [Privacidad](privacy.md#seguridad-de-los-archivos-de-partituras).
