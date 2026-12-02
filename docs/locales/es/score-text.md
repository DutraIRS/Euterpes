# Texto de la partitura

Una partitura es un archivo de texto LilyPond `.ly`. Euterpes usa ese texto como única copia de la partitura y lo lee en un modelo para dibujar, tocar y editar en el pentagrama. Al guardar se escribe exactamente el texto que ves. Consulte [Escribir música](writing.md) para saber cómo editarla.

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

El paquete `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly` (*El epitafio de Seikilos*, con un dibujo sobre el nombre del compositor, una página de palabras debajo de la música y sus palabras en griego y en letras latinas) es un ejemplo más amplio.

## Lo que se entiende

Euterpes lee la parte común de LilyPond, incluidas las diez piezas de la biblioteca:

- tonos relativos y absolutos, en cualquiera de los idiomas de nombres de notas de LilyPond (también elegidos con `\include "english.ly"`),
- acordes, ligaduras de prolongación y de expresión, grupos irregulares (también
  `\scaleDurations`), notas de adorno y varias voces y pentagramas (`\new Staff`,
  `\new PianoStaff`, `\parallelMusic`, `\change Staff`),
- claves, armaduras, compases, marcas de tempo y repeticiones,
- dinámicas, articulaciones, fermatas, trinos y demás adornos y marcas comunes,
- el pedal de sostenido (`\sustainOn`, `\sustainOff`), palabras en las notas (`^"dolce"`, `-\markup`),
- una imagen sobre el nombre del compositor: `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` en el `\header`, el PNG al lado de la partitura (16 es su altura en
  espacios de pentagrama), la imagen y el nombre centrados entre sí en el margen derecho; o
  sobre el título, como `dedication`; LilyPond 2.24 y posteriores imprímalo también,
- palabras debajo de la música: cada `\markup` de nivel superior después hay un párrafo, con espacio
  entre párrafos: `\justify-string` llena el ancho (Euterpes también sangra su primer
  línea; LilyPond no), `\wordwrap-string` lo deja irregular, `\fill-line` centra una línea,
  `\center-column { ... }` centra varias líneas mantenidas juntas, cada una en su propio `\italic`
  o `\bold`; `\with-url` crea un enlace que se abre con un clic,
- pentagramas ocultos mientras están vacíos, también en la primera línea, con
  `\with { \override VerticalAxisGroup.remove-first = ##t }`.

Sobre el pentagrama se dibujan ligaduras de expresión, articulaciones, fermatas, trinos y dinámicas.

Lo que Euterpes no entiende permanece en el texto, nunca se elimina y se indica como problema: subrayado en el texto, explicado al pasar el ratón y contabilizado en la barra inferior. El resto de la partitura sigue mostrándose y reproduciéndose. Los elementos que el lector conserva pero no dibuja no se consideran problemas.

## Adiciones propias de Euterpes

Un archivo puede contener datos que Euterpes solo lee (por ejemplo, de dónde proviene una imagen), en dos
Formas seguras de LilyPond:

- **campos `\header` personalizados**, cuyos nombres pueden tener guiones (`euterpes-source = "..."`);
  LilyPond mantiene los campos de encabezado desconocidos sin quejarse, y
- **funciones no operativas con argumentos de cadena simple**, definidas en un bloque en la parte superior del archivo
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) y llamó en el nivel superior,
  dentro de la música o alrededor de la música (`\euterpes-note "from page 12 of the scan"`). El archivo se compila
  en cualquier LilyPond sin inclusión, y Euterpes mantiene cada llamada y sus argumentos byte por byte.

Ambos leen tranquilamente: no son problemas, y no se les pierde ninguna nota.

## Dos grabadores

El pentagrama que editas es el grabador en vivo propio de Euterpes: rápido y lo suficientemente bueno para leer y editar. Para la página que imprime, LilyPond graba mejor el mismo texto. Consulte [Grabado LilyPond](lilypond.md).

## Seguridad

El lector de Euterpes nunca ejecuta código Scheme. LilyPond sí lo ejecuta al grabar, así que no grabes una partitura de una fuente no fiable sin revisar su contenido. Consulta [Privacidad](privacy.md#seguridad-de-los-archivos-de-partituras).
