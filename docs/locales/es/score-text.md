# Texto de partitura y edición

Una partitura es un archivo de texto LilyPond `.ly`. Euterpes usa ese texto como documento canónico y analiza un subconjunto admitido para mostrarlo y reproducirlo. Así se evita mantener un modelo editable separado que pueda divergir del archivo.

## Modelo de edición

Abre o escribe la partitura en el editor de texto. La vista en vivo refleja el texto analizado; no es un editor de notación independiente. Al guardar se conserva el texto escrito, no se regenera desde la vista. Si el analizador no reconoce una construcción, la representación puede quedar incompleta. Haz una copia de seguridad antes de editar partituras importantes.

Una estructura mínima:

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

Esto ilustra la notación LilyPond, pero no garantiza que el analizador actual admita todos los comandos. Consulta el ejemplo `euterpes/resources/scores/welcome.ly` incluido en el proyecto.

## Grabado

El lienzo integrado ofrece una vista interactiva inmediata. Si LilyPond está instalado, la aplicación puede utilizarlo para una vista grabada. Son renderizadores distintos: el lienzo en vivo prioriza la respuesta rápida y LilyPond produce el resultado de calidad de impresión.

## Compatibilidad y seguridad

Euterpes no implementa todo el lenguaje LilyPond. Scheme complejo, grabadores personalizados y comandos no admitidos pueden no representarse en la vista. El código LilyPond puede ejecutar Scheme al compilarse; no compiles partituras de fuentes no confiables sin revisarlas. Los importadores y formatos admitidos siguen en desarrollo; comprueba la aplicación y las pruebas del repositorio para conocer el comportamiento exacto de tu versión.