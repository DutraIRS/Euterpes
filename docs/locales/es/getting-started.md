# Primeros pasos

Euterpes es un programa de escritorio en fase inicial. Actualmente se ejecuta desde un entorno Python; no hay instalador público estable. Guarda el trabajo con frecuencia y conserva copias de seguridad.

## Requisitos

- Windows 10 o posterior, 64 bits.
- Python 3.12 o posterior.
- Dispositivo de salida de audio para reproducir.
- LilyPond 2.24 o posterior es opcional y solo se necesita para el grabado/vista previa con LilyPond. Trata con cautela partituras no confiables: los archivos LilyPond pueden contener expresiones Scheme ejecutables.

## Ejecutar desde el código fuente

Desde una copia del repositorio, crea un entorno e instala los requisitos declarados:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

Para ejecutar las pruebas en su lugar, usa `.venv\Scripts\python -m pytest`. Los comandos de lint, formato y tipos están en [configuración de desarrollo](development.md).

## Abrir y editar una partitura

Abre un archivo `.ly` con el comando Open de la aplicación o empieza con la partitura de bienvenida incluida. El editor de texto es la fuente autoritativa: la vista de partitura se obtiene al analizar ese texto. Edita el código fuente; las construcciones LilyPond no admitidas quizá no aparezcan correctamente en la vista en vivo. Consulta [Texto de partitura](score-text.md).

Usa la barra de transporte para reproducir, pausar y desplazarte por la partitura. Los controles del metrónomo permiten fijar o marcar un tempo. El backend de audio depende del dispositivo disponible; si no se oye nada, comprueba primero la salida de Windows seleccionada y el volumen de la aplicación.

## Limitaciones actuales

Euterpes es prealfa. La compatibilidad se limita al subconjunto documentado del analizador. La conversión OCR/OMR, la edición completa del lenguaje LilyPond, el reconocimiento de alturas por micrófono y el modo de práctica guiada son trabajo previsto, no funciones prometidas en esta versión. La vista en vivo no sustituye al grabado de calidad editorial de LilyPond.
