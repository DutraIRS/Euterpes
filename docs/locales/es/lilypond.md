# Grabado LilyPond

Euterpes extrae tu partitura, en vivo, mientras escribes. Para la página que imprima, también puede entregar
la partitura a [LilyPond](https://lilypond.org), el grabador que partitura en este formato fue
hecho para. LilyPond es **opcional**: Euterpes nunca lo descarga ni lo instala, y todo
El resto funciona sin él.

## Lo que obtienes

Cuando Euterpes encuentra LilyPond, el menú **Exportar** obtiene cuatro entradas:

- **Exportar como PDF con LilyPond**, y lo mismo que **PNG** y **SVG**.
- **Vista previa de impresión con LilyPond**: las páginas en una ventana de desplazamiento. Acercar y alejar, o ajustar
  el ancho. Haga clic cerca de una nota y el editor saltará al lugar donde está escrita. (LilyPond lazos
  notas al texto; Euterpes encuentra el enlace más cercano a su clic, así que haga clic cerca del
  cabeza de nota.)

El grabado tarda de unos segundos a un minuto y se ejecuta en segundo plano. Un archivo se escribe sólo donde
tu elegiste. Una imagen de varias páginas se escribe como `name-1.png`, `name-2.png`, etc.

Si LilyPond rechaza la puntuación, una ventana muestra lo que dijo, con las líneas a las que apunta. ** Ir
a línea** selecciona ese lugar en el texto.

Sin LilyPond las entradas están ocultas. La exportación integrada PDF, PNG y SVG siempre está ahí.

Un archivo que graba LilyPond guarda una copia de la partitura en su interior, como lo hacen las propias exportaciones de Euterpes, por lo que se abre aquí nuevamente sin perder nada; ver [Una copia de la partitura en cada archivo](import-export.md#a-copy-of-the-score-in-every-file).

## Decirle a Euterpes dónde está

Euterpes mira, en orden, al lugar elegido en **Opciones**, tu `PATH`, el Windows de siempre
Instale carpetas (`Program Files\LilyPond*` y `Programs\LilyPond*` en los datos de su aplicación local).
carpeta) y `lilypond.exe` en una carpeta que elija. Opciones ▸ LilyPond muestra si fue
encontrado y dónde, le permite elegir el archivo o carpeta y tiene **Buscar de nuevo** para después de
instalarlo. Si elige un lugar y no hay nada allí, Euterpes no usa otro silenciosamente
programa.

En la línea de comando: `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`.

## Seguridad

LilyPond ejecuta una partitura como un programa: los archivos pueden `\include` otros archivos y contener código de esquema
(`#( ... )`). Euterpes por lo tanto:

- le pide que confirme antes de grabar una partitura que contenga `\include` o Scheme, por lo que una partitura
  que descargaste no puedes ejecutar el código sin previo aviso. Sólo diga sí a las partituras que escribió o en las que confía: eso
  el código se ejecuta con el mismo acceso a su computadora que usted tiene;
- ejecuta LilyPond sin shell, con un límite de tiempo (el programa se detiene si tarda demasiado
  de largo), en una carpeta temporal que siempre se elimina después, con la partitura pasada como
  archivo en esa carpeta.

LilyPond ya no tiene modo seguro: sus desarrolladores lo eliminaron en la versión 2.23.12 por imposible
para hacerlo seguro, y las versiones posteriores se detiene con un error cuando se le solicita. Euterpes pide caja fuerte
modo (`-dsafe`) solo desde un LilyPond más antiguo que todavía lo tiene.

No se envía nada a ninguna parte.

## Límites

- Apuntar y hacer clic utiliza los enlaces que LilyPond escribe en sus páginas SVG. Puntuaciones con
  `\pointAndClickOff` no proporciona enlaces y la vista previa solo muestra las páginas.
- La vista previa es una instantánea: cambia el texto y ábrelo nuevamente.
