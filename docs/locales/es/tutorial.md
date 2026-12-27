# Tutorial: tus primeros 30 minutos

Un recorrido práctico. Cada paso dice qué hacer y qué deberías ver. Los pasos marcados como *opcional* necesitan un teclado MIDI, un micrófono o un instrumento; sáltalos si no tienes ninguno.

¿Prefieres un juego? *Ayuda ▸ El viaje de Orfeo* enseña las mismas habilidades en forma de aventura breve.

## 1. Instala y abre la primera partitura

1. Descarga **Euterpes-Setup.exe** de la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest) y ejecútalo. En Linux, toma uno de los paquetes para Linux de la misma página; consulta [Primeros pasos](getting-started.md#instalar).
2. Inicia Euterpes.

**Deberías ver** la página Escribir con el *Epitafio de Seikilos*, la canción completa más antigua que se conoce: el texto LilyPond a la izquierda, el pentagrama a la derecha. Si una ventana te pregunta dónde guardar tu biblioteca, acepta la sugerencia por ahora.

![La página Escribir](../../../website/assets/screenshots/write-light.png)

## 2. Reprodúcela

Pulsa **Ctrl+Espacio** o el botón verde Reproducir, abajo a la izquierda.

**Deberías ver** un cursor que recorre el pentagrama mientras suena la música. Pulsa **Ctrl+Espacio** otra vez para pausar y **Ctrl+.** para detener y volver al inicio. Mientras trabajas en la partitura, la tecla **Espacio** sola hace lo mismo.

Prueba la casilla **Tempo** junto a Reproducir: 50 reproduce a la mitad de velocidad. La partitura no cambia; solo la reproducción va más lenta.

## 3. Lleva el tiempo

Pulsa el botón **Metrónomo** de la barra inferior: el metrónomo empieza a marcar. Pulsa Reproducir: ahora marca el tiempo junto con la música. Pulsa el botón de nuevo para detenerlo. Su pequeña flecha abre la página Metrónomo y fija la cuenta previa.

**Deberías ver** un pequeño péndulo que oscila en el botón Metrónomo mientras marca, y oír un clic en cada tiempo, con un acento en el primer tiempo de cada compás.

## 4. Cambia una nota en el texto

1. En el texto, busca una nota como `d4` y cámbiala por `e4`.
2. Deja de escribir un momento.

**Deberías ver** la nota moverse en el pentagrama. La partitura sigue al texto un momento después de la pausa.

## 5. Rompe el texto y arréglalo

Escribe `zz4` en algún lugar entre las notas.

**Deberías ver** el texto no válido subrayado. Deja el ratón encima para leer qué está mal. La barra inferior cuenta los problemas; pulsa su signo para saltar al siguiente. Borra `zz4` y la línea desaparece. Todo lo demás sigue sonando y dibujándose: Euterpes conserva lo que no puede leer y te lo dice.

## 6. Pulsa una nota

Una pieza se abre en **Lectura** (**Vista**, el ojo del grupo *Ratón* de la pestaña Escribir),
donde un clic en una nota solo fija dónde empieza la reproducción, para que nada cambie por
accidente. Pulsa **E**, o **Editar**, el lápiz que hay debajo, para pasar a **Editar**. Luego pulsa una cabeza de
nota del pentagrama.

**Deberías ver** la nota resaltada y su texto seleccionado en el editor. También funciona al revés: mueve el cursor de texto y la nota correspondiente se ilumina.

## 7. Arrastra una nota

En Editar, elige **Mover**, la mano de la pestaña Escribir. Pulsa sobre una cabeza de
nota y arrástrala hacia arriba o hacia abajo.

**Deberías ver** una sombra de la nota que avanza paso a paso por el pentagrama. Suéltala: el texto cambia (otra letra u otra octava) y **Ctrl+Z** la devuelve en un solo paso. Ninguna otra nota del archivo cambia.

## 8. Usa la paleta

Haz clic en un símbolo de la cinta sobre el pentagrama para armarlo: un valor de nota
diferente (en la pestaña Notas), un silencio, un puntillo, un sostenido, un staccato
(Marcas), *mf*. Permanecerá pulsado, el puntero lo llevará sobre la partitura y la barra
inferior indicará qué está armado. Después pulsa cada nota a la que vaya, o arrastra el
símbolo sobre una nota. El mismo símbolo otra vez, **Esc** o un clic derecho lo desarma.
Sin nada en mano, un clic derecho abre un menú de lo que se puede hacer ahí.

Con un valor de nota armado, pulsa un lugar vacío del pentagrama para escribir una nota allí.

**Deberías ver** que el texto cambia para coincidir. Prueba también el teclado: con una nota seleccionada, **Arriba** y **Abajo** la mueven un paso, **Ctrl+Arriba** una octava, **3** la convierte en negra, **.** añade un puntillo, **+** un sostenido, **Supr** la convierte en silencio. Las letras **A** a **D**, **F** y **G** añaden una nota después de ella (**E** alterna entre Lectura y Editar). Consulta [Escribir música](writing.md).

## 9. Selecciona, copia y transpón

1. Arrastra un rectángulo sobre varias notas del pentagrama. (Mayús o Ctrl y clic añade o quita una; **Ctrl+A** selecciona todas).
2. Pulsa **Ctrl+C**, pulsa una nota más adelante y pulsa **Ctrl+V**.
3. Elige *Editar ▸ Transponer…*, selecciona *Por un intervalo*, *Subir*, *Segunda mayor* y aplícalo a *Las notas seleccionadas*.

**Deberías ver** la copia pegada después de la nota que pulsaste y las notas seleccionadas un tono más arriba. Cada acción es un solo paso para Deshacer.

## 10. Oculta el texto

Pulsa **Ctrl+T**, pulsa la lengüeta del divisor entre el texto y la partitura, o pulsa **Texto** en la pestaña Vista.

**Deberías ver** que el texto se desliza hacia la izquierda y la partitura ocupa toda la página. Pulsa **Ctrl+T** otra vez para recuperarlo tal como lo dejaste.

## 11. Guarda y exporta

Pulsa **Ctrl+S** y dale un nombre a la partitura. Luego pulsa **Exportar**, en el extremo derecho de la cinta.

**Deberías ver** un menú: PDF, PNG, JPEG, SVG, MIDI, WAV, FLAC, MP3, Ogg Vorbis, MusicXML y una copia como LilyPond. Elige *Exportar como PDF* y abre el archivo.

## 12. Practica

Abre **Práctica** (**Ctrl+2**). En la cinta, elige tu parte, por ejemplo *Mano derecha*, deja **Configuración** en *Teclas en pantalla y del ordenador* y pulsa **Empezar a practicar**.

![La página Práctica](../../../website/assets/screenshots/practice-light.png)

Toca la nota resaltada en las teclas en pantalla (o en la fila A, S, D, F… del ordenador). En *Espérame* la música se detiene hasta que tocas la nota correcta.

**Deberías ver** que la música se detiene en cada nota y sigue cuando la tocas. Al terminar, un resumen muestra cuántas notas encontraste y cuántas llegaron a tiempo. Si tienes un teclado MIDI, pulsa **Configuración** y elígelo en *Entrada*.

## 13. Repite en bucle un compás difícil

Mantén pulsado **Alt** y arrastra sobre dos o tres compases de la partitura; luego pulsa el botón Bucle de la barra inferior. Marca *Empezar más despacio y acelerar* para empezar al 60 por ciento y ganar un 10 por ciento en cada pasada.

**Deberías ver** los compases sombreados y la música volviendo a su inicio cada vez. Consulta [Practicar](practice.md).

## 14. Afina un instrumento (opcional)

Abre **Afinador** (**Ctrl+3**). Elige un instrumento, por ejemplo *Violín*, y pulsa **Tono largo** para oír la nota de una cuerda con la que afinar. O pulsa **Escuchar** y toca una cuerda.

![La página Afinador](../../../website/assets/screenshots/tuner-light.png)

**Deberías ver** una aguja que se centra cuando la cuerda está afinada, con el nombre de la nota y los cents por encima o por debajo.

## 15. Echa un vistazo

- **Metrónomo** (**Ctrl+4**): un metrónomo independiente con marcado del tempo por pulsaciones (Pulsar).
- **Biblioteca** (**Ctrl+5**): las piezas que guardas. *Abrir esta pieza* abre una.
- **Ritmo**, **Lectura a primera vista** y **Dictado**, las pestañas junto a Práctica en la página Práctica: toca un ritmo a tiempo, toca unos compases a primera vista o escribe una melodía que oyes. Consulta [Practicar](practice.md).
- *Ver ▸ Tema del programa*: prueba Oscuro o Sepia.

## ¿Qué sigue?

- [Escribir música](writing.md) para todo lo que puede hacer el editor del pentagrama.
- [Importar y exportar](import-export.md) para traer un archivo MusicXML o MIDI.
- [Atajos de teclado](keyboard-shortcuts.md).
