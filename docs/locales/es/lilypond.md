# Grabado LilyPond

Euterpes compone la partitura en directo mientras escribes. Para la página impresa, también puede
entregarla a [LilyPond](https://lilypond.org), el programa de grabado para el que se crearon las
partituras en este formato. LilyPond es **opcional**: Euterpes no lo descarga ni lo instala, y el resto del programa
funciona sin él.

## Lo que obtienes

Cuando Euterpes encuentra LilyPond, el menú **Exportar** gana cuatro entradas:

- **Exportar como PDF con LilyPond**, y lo mismo como **PNG** y **SVG**.
- **Vista previa de impresión con LilyPond**: las páginas en una ventana desplazable. Puedes ampliar, reducir o ajustar
  el ancho. Haz clic cerca de una nota y el editor saltará al lugar donde está escrita. (LilyPond enlaza
  las notas con el texto; Euterpes busca el enlace más cercano al clic, así que pulsa junto a la
  cabeza de nota.)

El grabado tarda de unos segundos a un minuto y se hace en segundo plano. Un archivo se escribe solo donde
tú elegiste. Una imagen de varias páginas se escribe como `name-1.png`, `name-2.png`, etc.

Si LilyPond rechaza la partitura, una ventana muestra el mensaje y las líneas indicadas. **Ir a la línea** selecciona ese punto en el texto.

Sin LilyPond las entradas están ocultas. La exportación propia a PDF, PNG y SVG siempre está ahí.

Un archivo dibujado por LilyPond contiene también una copia de la partitura, como las exportaciones propias de Euterpes, por lo que vuelve a abrirse aquí sin perder nada; consulta [Una copia de la partitura en cada archivo](import-export.md#una-copia-de-la-partitura-en-cada-archivo).

## Decirle a Euterpes dónde está

Euterpes busca, por este orden, en la ubicación elegida en **Opciones**, en `PATH`, en las carpetas habituales de instalación de Windows (`Program Files\LilyPond*` y `Programs\LilyPond*` dentro de la carpeta local de aplicación) y en `lilypond.exe` dentro de la carpeta elegida. La parte **LilyPond** de *Opciones ▸ Sonido* indica si se encontró y dónde, permite seleccionar el archivo o la carpeta e incluye **Buscar de nuevo** para usarlo después de instalarlo. Si eliges una ubicación y allí no hay nada, Euterpes no usa otro programa en silencio.

En la línea de comandos: `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`.

## Seguridad

LilyPond ejecuta una partitura como un programa: los archivos pueden incluir otros archivos con `\include` y contener código Scheme
(`#( ... )`). Por eso Euterpes:

- pide confirmación antes de dibujar una partitura que contenga `\include` o Scheme, de modo que una partitura
  descargada no pueda ejecutar código sin previo aviso. Di que sí solo para partituras propias o de confianza:
  el código se ejecuta con el mismo acceso que tú tienes al equipo;
- ejecuta LilyPond sin shell y con un límite de tiempo (lo detiene si tarda demasiado)
  en una carpeta temporal que siempre elimina después, pasando la partitura como
  archivo en esa carpeta.

LilyPond ya no tiene modo seguro: sus desarrolladores lo eliminaron en la versión 2.23.12 porque no podía hacerse seguro, y las versiones posteriores se detienen con un error si se solicita. Euterpes pide el modo seguro (`-dsafe`) solo a versiones antiguas que aún lo ofrecen.

No se envía nada a ninguna parte.

## Límites

- Apuntar y hacer clic usa los enlaces que LilyPond escribe en sus páginas SVG. Las partituras con
  `\pointAndClickOff` no proporcionan enlaces, así que la vista previa solo muestra las páginas.
- La vista previa es una instantánea: cambia el texto y vuelve a abrirla.
