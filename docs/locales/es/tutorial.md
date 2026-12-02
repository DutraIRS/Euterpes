# Tutorial: tus primeros 30 minutos

Un recorrido práctico. Cada paso dice qué hacer y qué debe ver. Los pasos marcados como *opcional* necesitan un teclado MIDI, un micrófono o un instrumento; omítelos si no tienes ninguno.

¿Prefieres un juego? *Ayuda ▸ El viaje de Orfeo* enseña las mismas habilidades que una aventura corta.

## 1. Instale y abra la primera partitura.

1. Descargue **Euterpes-Setup.exe** de la [última versión](https://github.com/DutraIRS/Euterpes/releases/latest) y ejecútelo.
2. Inicie Euterpes.

**Deberías ver** la página de escritura con la *Canción de Seikilos*, la canción completa más antigua conocida: el texto LilyPond a la izquierda, el pentagrama a la derecha. Si una ventana le pregunta dónde debería estar su biblioteca, acepte la sugerencia por ahora.

![La página de escritura](../../../website/assets/screenshots/write-light.png)

## 2. Juega

Presione **Ctrl+Espacio** o el botón verde Reproducir en la parte inferior izquierda.

**Deberías ver** un cursor moverse por el pentagrama mientras suena la música. Presione **Ctrl+Espacio** nuevamente para pausar y **Ctrl+.** para detener y volver al inicio.

Prueba el control **Tempo** junto a Reproducir: con 50 % se reproduce a la mitad de la velocidad. La partitura no cambia; solo es más lenta la reproducción.

## 3. Mantén el tiempo

Haga clic en el botón **Metrónomo** en la barra inferior: el metrónomo comienza a funcionar. Presione Reproducir: ahora hace clic junto con la música. Haga clic en el botón nuevamente para detenerlo. Su pequeña flecha abre la página Metrónomo y establece la cuenta atrás.

**Deberías ver** un pequeño péndulo balanceándose junto al botón del metrónomo mientras hace tictac, y escuchar un clic en cada tiempo, con un acento en el primer tiempo de cada compás.

## 4. Cambiar una nota en el texto.

1. En el texto, busque una nota como `d4` y cámbiela a `e4`.
2. Deja de escribir por un momento.

**Deberías ver** la nota moverse en el pentagrama. La partitura sigue al texto un momento después de la pausa.

## 5. Rompe el texto y corrígelo.

Escribe `zz4` en algún lugar entre las notas.

**Deberías ver** `zz4` subrayado en el texto. Pasa el ratón por encima para leer el problema. La barra inferior cuenta los problemas; haz clic en su icono para ir al siguiente. Elimina `zz4` y el subrayado desaparece. El resto sigue reproduciéndose y mostrándose: Euterpes conserva lo que no puede leer y te lo indica.

## 6. Haga clic en una nota

Una pieza se abre en **Leer**, donde un clic en una nota solo establece desde dónde
empieza la reproducción, para que nada cambie por accidente. Pulsa **E** o el botón
de lápiz junto a Deshacer para cambiar a **Editar**. Luego haz clic en una cabeza de
nota del pentagrama.

**Deberías ver** la nota resaltada y su texto seleccionado en el editor. También funciona al revés: mueve el cursor de texto y la nota correspondiente se ilumina.

## 7. Arrastra una nota

En Editar, elige **Mover**, la mano de la pestaña Escribir. Presiona una cabeza de
nota y arrástrala hacia arriba o hacia abajo.

**Deberías ver** una vista previa de la nota mientras la arrastras por el pentagrama. Al soltar, cambia el texto (la nota o la octava) y **Ctrl+Z** lo revierte en un solo paso. Ninguna otra nota del archivo cambia.

## 8. Usa la paleta

Haz clic en un símbolo de la cinta sobre el pentagrama para armarlo: un valor de nota
diferente (en la pestaña Notas), un silencio, un puntillo, un sostenido, un staccato
(Marcas), *mf*. Permanecerá pulsado y una línea bajo la cinta indicará qué está armado.
Después pulsa cada nota a la que corresponda o arrastra el símbolo sobre una nota.
El mismo símbolo una segunda vez, o **Detener**, lo desarma.

Con un valor de nota armado, haga clic en un lugar vacío del pentagrama para escribir una nota allí.

**Deberías ver** el cambio de texto para que coincida. Pruebe también el teclado: con una nota seleccionada, **Arriba** y **Abajo** la mueven un paso, **Ctrl+Arriba** una octava, **3** la convierte en una negra, **.** agrega un punto, **+** un sostenido, **Delete** la convierte en un silencio. Las letras **A** a **G** añaden una nota después. Consulta [Escribir música](writing.md).

## 9. Seleccionar, copiar y transponer

1. Arrastra un rectángulo sobre varias notas del pentagrama. (Shift o Ctrl y haga clic en agrega o elimina uno; **Ctrl+A** selecciona todo).
2. Presione **Ctrl+C**, haga clic en una nota más adelante y presione **Ctrl+V**.
3. Elija *Editar ▸ Transponer…*, seleccione *Por un intervalo*, *Arriba*, *Segunda mayor* y aplíquelo a *Las notas seleccionadas*.

**Deberías ver** la copia pegada después de la nota en la que hiciste clic y las notas seleccionadas en un tono más alto. Cada acción es un paso para Deshacer.

## 10. Ocultar el texto

Presione **Ctrl+T**, o use el primer botón en la barra de herramientas.

**Deberías ver** el texto deslizarse hacia la izquierda y la partitura ocupa toda la página. Presiona **Ctrl+T** nuevamente para recuperarlo como lo dejaste.

## 11. Guardar y exportar

Presiona **Ctrl+S** y dale un nombre a la partitura. Luego haga clic en **Exportar** en la barra de herramientas.

**Deberías ver** un menú: PDF, PNG, SVG, MIDI, WAV, MP3, MusicXML y una copia como LilyPond. Elija *Exportar como PDF* y abra el archivo.

## 12. Practica

Abre **Práctica** (**Ctrl+2**). Elige tu parte, por ejemplo *Mano derecha*, deja la entrada en *Teclas en pantalla y del ordenador* y pulsa **Comenzar a practicar**.

![La página de práctica](../../../website/assets/screenshots/practice-light.png)

Toque la nota resaltada en las teclas en pantalla (o en la fila A, S, D, F... de la computadora). En *Espérame* la música se mantiene hasta que tocas la nota correcta.

**Deberías ver** que la música se detiene en cada nota y continúa cuando la tocas. Cuando termines, un resumen muestra cuántas notas encontraste y cuántas llegaron a tiempo. Con un teclado MIDI, elígelo en *Seguirás jugando*.

## 13. Haz un bucle en una barra dura

Mantén presionado **Alt** y arrastra dos o tres compases de la partitura, luego presiona el botón Bucle en la barra inferior. Marque *Empezar más lento, luego acelerar* para comenzar al 60 por ciento y ganar un 10 por ciento en cada pasada.

**Deberías ver** las barras sombreadas y la música vuelve a su inicio cada vez. Consulte [Practicando](practice.md).

## 14. Afinar un instrumento (opcional)

Abre **Afinador** (**Ctrl+3**). Elige un instrumento, por ejemplo *Violín*, y pulsa **Reproducir tono** para afinar una cuerda. También puedes pulsar **Escuchar** y tocar la cuerda.

![La página del afinador](../../../website/assets/screenshots/tuner-light.png)

**Deberías ver** una aguja que se centra cuando la cuerda está afinada, con el nombre de la nota y las centésimas arriba o abajo.

## 15. Mira a tu alrededor

- **Metrónomo** (**Ctrl+4**): un clic independiente con tap tempo.
- **Biblioteca** (**Ctrl+5**): las piezas que guardas. *Abierto a practicar* abre uno.
- *Ver ▸ Tema*: prueba Oscuro o Sepia.

## ¿Qué sigue?

- [Escribir música](writing.md) para todo lo que puede hacer el editor de partituras.
- [Importar y exportar](import-export.md) para traer un archivo MusicXML o MIDI.
- [Atajos de teclado](keyboard-shortcuts.md).
