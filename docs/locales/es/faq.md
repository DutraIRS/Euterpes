# Preguntas frecuentes

## ¿Está Euterpes listo para editar partituras a diario?

No. Es software prealfa. Conserva copias de seguridad del código fuente y cuenta con limitaciones del analizador o de la interfaz. Aún no hay una versión estable.

## ¿Admite todos los archivos LilyPond?

No. Euterpes analiza un subconjunto documentado y en evolución. La sintaxis no admitida puede conservarse en el texto aunque no aparezca, o se represente de otra manera, en la vista en vivo. LilyPond sigue siendo la referencia para el grabado completo.

## ¿Necesito tener instalado LilyPond?

No para la vista interactiva de partituras integrada. LilyPond es opcional y se utiliza para integrar la vista previa y la salida grabadas. Evita compilar archivos `.ly` que no sean de confianza, porque LilyPond admite Scheme ejecutable.

## ¿Por qué no se oye la reproducción?

Comprueba que Windows tenga un dispositivo de salida activo y que Euterpes no esté silenciado en el mezclador de volumen. El hardware y los controladores de audio varían; conviene probar la reproducción en el equipo de destino.

## ¿Puedo importar un escaneo o un archivo MIDI?

El trabajo de importación está en curso. No dependas de un flujo de importación concreto a menos que esté presente y documentado en la versión exacta que utilizas. La hoja de ruta contempla el reconocimiento de partituras mediante motores OMR externos y rutas de conversión; eso no equivale a una función OCR estable ya publicada.

## ¿Puedo practicar con un micrófono o un teclado MIDI?

Son líneas de trabajo previstas, no prestaciones que se admitan actualmente para usuarios finales. Consulta la [hoja de ruta](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md).

## ¿Dónde puedo informar de un defecto?

Usa el [rastreador de incidencias de GitHub](https://github.com/DutraIRS/Euterpes/issues). Incluye el sistema operativo, la versión de Python, los pasos para reproducir el problema y un archivo de partitura mínimo, si es seguro compartirlo.
