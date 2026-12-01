# Desarrollo

## Configuración

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(En Linux y macOS: `.venv/bin/python`). Python 3.12 o posterior. Todo se instala dentro de `.venv`; No entra nada en el sistema Python.

En Linux, dos paquetes de sistema son lo primero: los encabezados ALSA, porque `python-rtmidi` no tiene Linux.
wheel y se compila durante la instalación, y PortAudio para el sonido (Debian y Ubuntu:
`sudo apt install libasound2-dev libportaudio2`). `bash packaging/build-linux.sh` construye la aplicación
carpeta, la `.tar.gz` y la `.deb`; `packaging/make_appimage.sh` convierte la carpeta en una AppImage.

## Correr

```
.venv\Scripts\python -m euterpes            # the app
.venv\Scripts\python -m euterpes piece.ly   # open a file
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` comprueba, sin ventana, que todo importa y funciona. La compilación lo ejecuta en el programa empaquetado.

## Los cheques

Ejecute todos estos antes de cada confirmación; CI ejecuta el mismo conjunto.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**: pruebas unitarias, de propiedad (hipótesis), de oro, de arquitectura y de contrato, con cobertura de sucursales (puerta: 85 por ciento). Las pruebas reflejan el paquete: `tests/core/test_model.py` para `core/model.py`. Los creadores de puntajes compartidos están en `tests/builders.py`; Las falsificaciones para los puertos están en `tests/fakes.py`. Las pruebas de UI se ejecutan fuera de la pantalla.
- **ruff**: linting con reglas de cadena de documentos (estilo Google) y un límite de complejidad de 10 por función.
- **mypy**: estricto, sobre `euterpes/core` y `euterpes/services`.

Marcas: `-m "not lilypond"` se salta las pruebas que necesitan LilyPond; `-m hardware` ejecuta sólo las pruebas que necesitan un dispositivo real.

`tests/test_architecture.py` aplica las capas. Ejecútelo después de agregar cualquier importación.

### Verifique en la ventana real, no solo en las pruebas

Una suite verde demuestra poco sobre lo que ve una persona: muchas pruebas de UI verifican los números, no la pantalla. Una función cuenta como funcional una vez que se ha introducido en la ventana real y se ha observado.

- **Las capturas de pantalla legibles fuera de la pantalla** necesitan tanto `QT_QPA_PLATFORM=offscreen` como `QT_QPA_FONTDIR=C:/Windows/Fonts`; sin la segunda, cada letra es un cuadro vacío.
- **Nunca toques tus propias preferencias:** configura `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` y `LOCALAPPDATA=<scratch>/local` antes de importar Qt. El conjunto de pruebas y el `tools/screenshots.py` ya lo hacen.
- **Condúcelo como lo haría una persona:** construye `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`, muéstralo y usa clics y teclas de `QTest` en los widgets reales. Reproducción avanzada con `clock.advance(dt)` y `window._tick()`. Vuelva a leer el texto de la sesión y lo que se le pidió al `RecordingSynth` que reprodujera, luego guarde el `window.grab()` y mírelo.
- **Pruebe los bordes:** dos pentagramas, acordes, silencios, ligaduras, grupos irregulares, la primera y última nota, modos de página, desplazamiento y seguimiento, zoom, otro tema, una gran biblioteca, Deshacer y Rehacer.

## ¿Qué hay en el disco?

Congelada en 0.9.0, la primera versión beta: cada versión posterior los lee y un cambio necesita una migración.
`tests/test_formats.py` falla cuando uno se rompe.

| Qué | Dónde | Versión |
|---|---|---|
| Una puntuación | un archivo `.ly` | Propio de LilyPond |
| Una pieza de biblioteca | `metadata.json` al lado de la partitura, en una carpeta con el nombre de la pieza | `format`, 1 (un archivo sin él es 1); los campos que otros añaden se mantienen |
| Una carrera grabada | `take.json` y `microphone.wav` | `format`, 1 |
| Historia de la práctica | `practice-progress.json` | `version`, 1; el archivo de una versión posterior se deja solo, uno ilegible pasa a llamarse `.unreadable` |
| Preferencias | QSettings: las claves del `euterpes/settings.py` | no se ha quitado ninguna llave ni se le ha dado otro tipo |

Las partituras, los metadatos y el historial de práctica se escriben con `core.files.write_safely`: completo o
en absoluto.

## Herramientas

| Herramienta | Hace |
|---|---|
| `tools/screenshots.py <folder>` | Representa cada página del programa real, clara y oscura, en archivos PNG. |
| `tools/build_site.py` (`python -m tools.build_site`) | Representa `docs/` y el sitio web en `website/`. |
| `tools/make_icon.py`, `make_smufl_subset.py` | El icono y el subconjunto de fuentes musicales. |

La documentación se encuentra en `docs/`; traducciones en `docs/locales/<code>/`. El sitio se genera: no edite el HTML generado a mano y confirme el `website/` reconstruido con cambios en la documentación. Mantenga las afirmaciones sobre lo que muestran el código y las pruebas.

## Construya los paquetes Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Esto ejecuta las pruebas, crea la carpeta PyInstaller, el zip portátil (`dist\Euterpes-Portable.zip`) y el instalador de Inno Setup (`dist\Euterpes-Setup.exe`, necesita Inno Setup 6) y ejecuta el `--self-test` del programa empaquetado. También envía `euterpes-cli.exe` junto a `Euterpes.exe`.

## Pruebe el instalador

Después de construir:

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

El guión nunca toca tu propio Euterpes. Crea un instalador de sonda desde `dist\Euterpes` con otro nombre (*EuterpesProbe*: su propia entrada de desinstalación, clave de configuración y carpeta de datos), lo instala silenciosamente en una carpeta temporal, ejecuta la autoprueba del programa instalado con su configuración en esa carpeta, verifica el acceso directo del menú Inicio y la entrada de desinstalación, desinstala y verifica que no quede nada más que lo que debía quedarse. Con `-DeleteData`, el desinstalador elimina una biblioteca desechable, la configuración de la sonda y su carpeta de datos. Con `-Interactive` la desinstalación pasa por el propio windows del desinstalador: `packaging\test_data_form.py` responde "¿eliminar completamente?", comprueba que el formulario de datos se abre con la casilla vacía, marca `-DeleteData`, pulsa OK, guarda la imagen del formulario y cierra el mensaje final. Envía mensajes de ventana y nunca mueve el mouse, aunque el windows se muestra por un momento. En el end, el script compara la configuración real con una copia tomada al principio y falla si cambian. El registro y la imagen del formulario permanecen en la carpeta temporal. `-Soundfont light|standard|best` también prueba una descarga de soundfont.

## Un recorrido por el módulo

Para agregar una característica generalmente se toca, en orden:

1. `core/`: la lógica de dominio, con pruebas unitarias y de propiedades.
2. `services/`: el caso de uso que lo compone, con falsificaciones en las pruebas.
3. `adapters/`: el hardware o programa real, con pruebas por contrato contra el falso.
4. `ui/`: los widgets, probados fuera de la pantalla.
5. `docs/` y `CHANGELOG.md`.

Consulte [Arquitectura](architecture.md).
