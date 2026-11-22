# Tutorial: tus primeros 30 minutos

Un recorrido práctico. Cada paso dice qué hacer y qué deberías ver. Los pasos *opcionales* necesitan un teclado MIDI, un micrófono o un instrumento; sáltalos si no tienes.

¿Prefieres un juego? *Help ▸ Orpheus' Journey* enseña las mismas habilidades como una breve aventura.

## 1. Instalar y abrir la primera partitura

1. Descarga **Euterpes-Setup.exe** de la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest) y ejecútalo.
2. Inicia Euterpes.

**Deberías ver** la página Write con la *Song of Seikilos*, la canción completa más antigua que se conoce: texto LilyPond a la izquierda, pentagrama a la derecha. Si una ventana pregunta dónde guardar tu biblioteca, acepta por ahora la sugerencia.

![La página Write](../../../website/assets/screenshots/write-light.png)

## 2. Escucharla

Pulsa **Ctrl+Espacio** o el botón verde Play, abajo a la izquierda.

**Deberías ver** un cursor recorrer el pentagrama mientras suena la música. Pulsa **Ctrl+Espacio** de nuevo para pausar y **Ctrl+.** para parar y volver al principio.

Prueba el cuadro **Tempo** junto a Play: 50 suena a media velocidad. La partitura no cambia; solo la reproducción es más lenta.

## 3. Llevar el pulso

Pulsa el botón **Metronome** de la barra inferior: el metrónomo empieza a sonar. Pulsa Play: ahora marca el pulso con la música. Pulsa el botón otra vez para pararlo. Su flecha abre la página del metrónomo y la cuenta previa.

**Deberías ver** un pequeño péndulo oscilar junto al botón Metronome mientras suena, y oír un clic en cada pulso, acentuado en el primero de cada compás.

## 4. Cambiar una nota en el texto

1. En el texto, busca una nota como `d4` y cámbiala por `e4`.
2. Deja de escribir un momento.

**Deberías ver** la nota moverse en el pentagrama. La partitura sigue al texto un instante después de tu pausa.

## 5. Romper el texto y arreglarlo

Escribe `zz4` entre las notas.

**Deberías ver** el sinsentido subrayado en el texto. Deja el ratón sobre él para leer qué falla. La barra inferior cuenta los problemas; pulsa su señal para ir al siguiente. Borra `zz4` y la línea desaparece. Todo lo demás siguió sonando y dibujándose: Euterpes conserva lo que no sabe leer y te lo dice.

## 6. Hacer clic en una nota

Haz clic en una cabeza de nota del pentagrama.

**Deberías ver** la nota resaltada y su texto seleccionado en el editor. Funciona también al revés: mueve el cursor del texto y la nota correspondiente se ilumina.

## 7. Arrastrar una nota

Pulsa sobre una cabeza de nota y arrástrala hacia arriba o abajo.

**Deberías ver** una sombra de la nota avanzar por el pentagrama. Suelta: el texto cambia (otra letra u otra octava) y **Ctrl+Z** lo deshace en un paso. Ninguna otra nota del archivo cambia.

## 8. Usar la paleta

Haz clic en una nota y luego en un símbolo de la paleta sobre el pentagrama: otro valor de nota, un silencio, un puntillo, un sostenido, un picado, *mf*. O arrastra un símbolo sobre una nota.

Con un valor de nota elegido, haz clic en un lugar vacío del pentagrama para escribir allí una nota.

**Deberías ver** el texto cambiar en consecuencia. Prueba también el teclado: con una nota seleccionada, **Arriba** y **Abajo** la mueven un grado, **Ctrl+Arriba** una octava, **3** la hace negra, **.** añade un puntillo, **+** un sostenido, **Supr** la convierte en silencio. Las letras **A** a **G** añaden una nota detrás. Mira [Escribir música](writing.md).

## 9. Seleccionar, copiar y transportar

1. Arrastra un rectángulo sobre varias notas. (Mayús o Ctrl y clic añade o quita una; **Ctrl+A** selecciona todo.)
2. Pulsa **Ctrl+C**, haz clic en una nota posterior y pulsa **Ctrl+V**.
3. Elige *Edit ▸ Transpose…*, luego *By an interval*, *Up*, *Major second* y aplícalo a *The selected notes*.

**Deberías ver** la copia pegada tras la nota en la que hiciste clic y las notas seleccionadas un tono más agudas. Cada acción es un paso para Deshacer.

## 10. Ocultar el texto

Pulsa **Ctrl+T** o el primer botón de la barra de herramientas.

**Deberías ver** el texto deslizarse a la izquierda y la partitura ocupar toda la página. Pulsa **Ctrl+T** de nuevo para traerlo tal como lo dejaste.

## 11. Guardar y exportar

Pulsa **Ctrl+S** y dale un nombre a la partitura. Luego haz clic en **Export** en la barra de herramientas.

**Deberías ver** un menú: PDF, PNG, SVG, MIDI, WAV, MP3, MusicXML y una copia como LilyPond. Elige *Export as PDF* y abre el archivo.

## 12. Practicar

Abre **Practice** (**Ctrl+2**). Elige tu parte, por ejemplo *Right hand*, deja la entrada en *On-screen and computer keys* y pulsa **Start practicing**.

![La página Practice](../../../website/assets/screenshots/practice-light.png)

Toca la nota resaltada en el teclado en pantalla (o la fila A, S, D, F… del teclado). En *Wait for me* la música espera hasta que toques la nota correcta.

**Deberías ver** la música detenerse en cada nota y seguir cuando la tocas. Al terminar, un resumen muestra cuántas notas encontraste y cuántas fueron a tiempo. Con un teclado MIDI, elígelo en *You play on*.

## 13. Repetir un compás difícil

Mantén **Alt** y arrastra sobre dos o tres compases de la partitura, y pulsa el botón Loop de la barra inferior. Marca *Start slower, then speed up* para empezar al 60 por ciento y ganar un 10 por ciento en cada pasada.

**Deberías ver** los compases sombreados y la música volver a su inicio cada vez. Mira [Practicar](practice.md).

## 14. Afinar un instrumento (opcional)

Abre **Tuner** (**Ctrl+3**). Elige un instrumento, por ejemplo *Violin*, y pulsa **Play tone** para oír la nota de una cuerda. O pulsa **Listen** y toca una cuerda.

![La página Tuner](../../../website/assets/screenshots/tuner-light.png)

**Deberías ver** una aguja que se centra cuando la cuerda está afinada, con el nombre de la nota y los cents por encima o por debajo.

## 15. Echar un vistazo

- **Metronome** (**Ctrl+4**): un clic independiente con tap tempo.
- **Composition** (**Ctrl+5**): añade un pentagrama para flauta, violonchelo y más.
- **Library** (**Ctrl+6**): las piezas que guardas. *Open to practice* abre una.
- *View ▸ Theme*: prueba Dark o Sepia.

## ¿Y ahora?

- [Escribir música](writing.md), para todo lo que hace el editor de pentagrama.
- [Importar y exportar](import-export.md), para traer un archivo MusicXML o MIDI.
- [Atajos de teclado](keyboard-shortcuts.md).
