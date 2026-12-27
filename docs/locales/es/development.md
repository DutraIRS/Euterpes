# Desarrollo

## Configuración

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(En Linux y macOS: `.venv/bin/python`). Python 3.12 o posterior. Todo se instala dentro de `.venv`; no se añade nada al Python del sistema.

Para importar escaneos desde el código fuente, ejecuta una vez `.venv\Scripts\python tools\fetch_engines.py`: descarga en `engines/homr` los tres modelos con los que homr lee la música y los tres con los que RapidOCR lee las palabras, y rechaza cada uno si su SHA-256 no coincide. Los scripts de empaquetado lo ejecutan antes de compilar.

En Linux, primero hacen falta dos paquetes del sistema: las cabeceras de ALSA, porque `python-rtmidi` no tiene
wheel para Linux y se compila durante la instalación, y PortAudio para el sonido (Debian y Ubuntu:
`sudo apt install libasound2-dev libportaudio2`). `bash packaging/build-linux.sh` construye la carpeta
de la aplicación, el `.tar.gz` y el `.deb`; `packaging/make_appimage.sh` convierte la carpeta en una AppImage.

## Ejecutar

```
.venv\Scripts\python -m euterpes            # the app
.venv\Scripts\python -m euterpes piece.ly   # open a file
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` comprueba, sin ventana, que todo importa y funciona. La compilación lo ejecuta en el programa empaquetado.

## Comprobaciones

Ejecuta todo esto antes de cada commit; CI ejecuta el mismo conjunto.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**: pruebas unitarias, de propiedades (Hypothesis), golden, de arquitectura y de contrato, con cobertura de ramas (umbral: 85 %, y 90 % para `euterpes/core`). Las pruebas reflejan el paquete: `tests/core/test_model.py` para `core/model.py`. Los constructores compartidos están en `tests/builders.py`; los dobles de prueba de los puertos, en `tests/fakes.py`. Las pruebas de interfaz se ejecutan sin pantalla.
- **ruff**: análisis estático con reglas de docstrings (estilo Google) y un límite de complejidad de 10 por función.
- **mypy**: estricto, sobre `euterpes/core`, `euterpes/services` y `euterpes/mobile.py`.

La CI también audita las dependencias en busca de vulnerabilidades conocidas (`pip-audit`) y compila la aplicación de Android con sus pruebas unitarias de Kotlin (ver [Euterpes en Android](android.md#compilacion)).

Marcas: `-m "not lilypond"` omite las pruebas que necesitan LilyPond; `-m hardware` ejecuta solo las pruebas que necesitan un dispositivo real.

`tests/test_architecture.py` hace cumplir las capas. Ejecútalo después de añadir cualquier importación.

### Comprueba en la ventana real, no solo en las pruebas

Un conjunto de pruebas en verde demuestra poco sobre lo que ve una persona: muchas pruebas de interfaz comprueban números, no la pantalla. Una función solo se da por buena cuando se ha manejado en la ventana real y se ha mirado.

- **Las capturas legibles fuera de pantalla** necesitan tanto `QT_QPA_PLATFORM=offscreen` como `QT_QPA_FONTDIR=C:/Windows/Fonts`; sin la segunda, cada letra es un cuadro vacío.
- **Nunca toques tus propias preferencias:** configura `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` y `LOCALAPPDATA=<scratch>/local` antes de importar Qt. El conjunto de pruebas y el `tools/screenshots.py` ya lo hacen.
- **Manéjala como lo haría una persona:** construye `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`, muéstrala y usa clics y teclas de `QTest` en los widgets reales. Avanza la reproducción con `clock.advance(dt)` y `window._tick()`. Lee después el texto de la sesión y lo que se le pidió tocar al `RecordingSynth`, guarda la imagen de `window.grab()` y mírala.
- **Prueba los casos límite:** dos pentagramas, acordes, silencios, ligaduras, quiálteras, la primera y la última nota, los modos de páginas, desplazamiento y seguimiento, el zoom, otro tema, una pieza grande de la biblioteca, Deshacer y Rehacer.

## Qué hay en el disco

Congelado en 0.9.0, la primera beta: todas las versiones posteriores leen estos formatos, y un cambio necesita una migración.
`tests/test_formats.py` falla cuando uno se rompe.

| Qué | Dónde | Versión |
|---|---|---|
| Una partitura | un archivo `.ly` | la propia de LilyPond |
| Una pieza de la biblioteca | `metadata.json` junto a la partitura, en una carpeta con el nombre de la pieza | `format`, 1 (un archivo sin él es 1); los campos que añadan otros se conservan |
| Una sesión grabada | `take.json` y `microphone.wav` | `format`, 1 |
| Historial de práctica | `practice-progress.json` | `version`, 1; el archivo de una versión posterior se deja intacto, uno ilegible se renombra a `.unreadable` |
| Preferencias | QSettings: las claves de `euterpes/settings.py` | no se quita ninguna clave ni se cambia su tipo |

Las partituras, los metadatos y el historial de práctica se escriben con `core.files.write_safely`: enteros o
nada.

## Herramientas

| Herramienta | Qué hace |
|---|---|
| `tools/screenshots.py <folder>` | Genera capturas de cada página del programa real, en claro y en oscuro, como archivos PNG. |
| `tools/build_site.py` (`python -m tools.build_site`) | Genera `docs/` y el sitio web en `website/`. |
| `tools/fetch_engines.py` | Los modelos de homr y de su lector de texto, fijados por SHA-256, en `engines/`. |
| `tools/accuracy/benchmark.py train` (o `test --at COMMIT`) | Lee el banco de pruebas de la importación de música impresa: un conjunto de entrenamiento y uno de prueba (`tools/accuracy/benchmark.json`), cada uno con escaneos de impresos reales, piezas sintéticas y PDF de Mutopia, estos dos últimos leídos como escaneo y a partir de los signos del propio PDF. Cada pieza se lee en un proceso propio y se guarda en cuanto se lee, de modo que una ejecución detenida sigue donde estaba. `--at COMMIT` lee con el programa de un commit, `--compare` pone dos columnas lado a lado, pieza por pieza. El conjunto de prueba está cerrado: solo se lee para una versión, con un programa confirmado, y no se nombra ninguna de sus piezas. |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | Una pieza o un tipo de pieza del conjunto de entrenamiento, con lo que la lectura omitió o inventó. |
| `tools/accuracy/accuracy_table.py` | Muestra los últimos números de cada columna, guardados en `ACCURACY-TABLE.csv`: una ejecución de `benchmark.py` pone allí cada columna que lee. |
| `tools/accuracy/release_record.py VERSION RUN` | Publica lo que lee una versión: `tools/accuracy/releases/VERSION.json` y `ACCURACY.md`. Se niega cuando un número es más bajo que en la versión anterior. |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | Piezas nuevas para el banco de pruebas: música compuesta al azar a partir de una semilla y grabada por LilyPond, para probar el lector con piezas sobre las que nunca se corrigió. |
| `tools/i18n.py extract`, `check`, `merge`, `rename` | Reúne el texto de la interfaz en `messages.json`; informa de las traducciones que faltan, las obsoletas y las rotas; añade las traducciones de un archivo JSON; conserva las traducciones de un texto reformulado. |
| `tools/make_icon.py`, `make_smufl_subset.py` | El icono y el subconjunto de la fuente musical. |

La documentación está en `docs/`; las traducciones, en `docs/locales/<code>/`. El sitio se genera, y se vuelve a construir a partir de `docs/` cada vez que cambia `main` (`.github/workflows/pages.yml`); mientras la versión de `main` no esté publicada, espera, y se construye al publicarla. No edites a mano el HTML generado, y haz commit del `website/` regenerado junto con los cambios de documentación. Limita las afirmaciones a lo que muestran el código y las pruebas.

## Construir los paquetes de Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Esto ejecuta las pruebas, crea la carpeta PyInstaller, el zip portátil (`dist\Euterpes-Portable.zip`) y el instalador de Inno Setup (`dist\Euterpes-Setup.exe`, necesita Inno Setup 6) y ejecuta el `--self-test` del programa empaquetado. También incluye `euterpes-cli.exe` junto a `Euterpes.exe`.

## Probar el instalador

Después de construir:

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

El script nunca toca tu copia de Euterpes. Crea un instalador de prueba desde `dist\Euterpes` con otro nombre (*EuterpesProbe*, con su propia entrada de desinstalación, clave de configuración y carpeta de datos), lo instala silenciosamente en una carpeta temporal, ejecuta la autocomprobación con la configuración de esa carpeta, verifica el acceso directo del menú Inicio y la entrada de desinstalación, lo desinstala y comprueba que solo permanezca lo esperado. Con `-DeleteData`, el desinstalador elimina una biblioteca desechable, la configuración de prueba y su carpeta de datos. Con `-Interactive`, la desinstalación pasa por la interfaz del desinstalador: `packaging\test_data_form.py` responde a «¿eliminar por completo?», comprueba que el formulario de datos se abra con la casilla desmarcada, la marca si se usa `-DeleteData`, pulsa Aceptar, guarda una imagen del formulario y cierra el mensaje final. El script envía mensajes de ventana y nunca mueve el ratón, aunque la ventana aparece un momento. Al final compara la configuración actual con una copia inicial y falla si cambió. El registro y la imagen permanecen en la carpeta temporal. `-Soundfont light|standard|best` también prueba la descarga de un soundfont.

## Un recorrido por los módulos

Añadir una función suele tocar, por orden:

1. `core/`: la lógica de dominio, con pruebas unitarias y de propiedades.
2. `services/`: el caso de uso que la compone, con dobles falsos en las pruebas.
3. `adapters/`: el hardware o programa real, con pruebas de contrato frente al doble falso.
4. `ui/`: los widgets, probados fuera de pantalla.
5. `docs/` y `CHANGELOG.md`.

Consulta [Arquitectura](architecture.md).
