# Reproducción y metrónomo

Euterpes convierte los eventos de partitura admitidos en notas temporizadas para su reproducción. Las posiciones musicales escritas utilizan valores racionales exactos internamente; la conversión a segundos ocurre en el límite de audio. El transporte ofrece controles básicos de reproducción y temporización, mientras que el metrónomo proporciona programaciones de clics y herramientas de tempo.

## Reproducción

Conecta un dispositivo de salida de audio antes de iniciar la reproducción. La aplicación programa notas sintetizadas con referencia al reloj del flujo de audio, de modo que la salida audible y el cursor de la partitura comparten una referencia temporal. Los sonidos de instrumentos disponibles se sintetizan; no se trata de una biblioteca orquestal de muestras.

La implementación actual tiene limitaciones heredadas del analizador de partituras y del modelo de reproducción. Es posible que la sintaxis, las articulaciones, las dinámicas o los detalles de instrumentos no admitidos no suenen como se espera. Si la representación en vivo difiere, toma la partitura fuente y la salida de LilyPond como referencias autorizadas de la notación.

## Metrónomo

El metrónomo puede generar clics a partir de la temporización de la partitura o funcionar de forma independiente a un tempo elegido. El motor de temporización gestiona pulsos según el compás, grupos de pulsos, anacrusas y programaciones de cuenta atrás. Los controles expuestos por la aplicación actual pueden ser más limitados que las capacidades del motor de temporización.

## Todavía no es una plataforma de práctica

La evaluación de entrada MIDI, el seguimiento de alturas mediante micrófono y un acompañamiento que espere al intérprete son capacidades previstas. No se debe suponer que estén disponibles en la aplicación actual. Consulta [ROADMAP.md](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md) para conocer la dirección del proyecto y las notas de versión para ver los cambios implementados.
