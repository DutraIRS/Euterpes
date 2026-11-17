# Desarrollo

## Configuración

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(En Linux y macOS: `.venv/bin/pip`.)

Python 3.12 o posterior. Todo se instala dentro de `.venv`; nada se instala en el Python del sistema.

## Ejecutar

```
.venv\Scripts\python -m euterpes
```

## Comprobaciones

Ejecuta todas estas comprobaciones antes de cada commit; CI ejecuta exactamente el mismo conjunto.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: pruebas unitarias, de propiedades (Hypothesis), de referencia, de arquitectura y de contrato, con cobertura de ramas (umbral: 85 % global y 90 % en `core`).
- ruff: análisis estático con reglas de docstrings y un límite de complejidad de 10 por función.
- mypy: modo estricto sobre `euterpes/core` y `euterpes/services`.

Marcas: las pruebas `lilypond` solo se ejecutan donde está instalado LilyPond; las pruebas `hardware` requieren un dispositivo real y solo se ejecutan cuando se seleccionan con `-m hardware`.

La documentación fuente está en `docs/` y el sitio estático Rational Web se genera a partir de esas páginas Markdown. Regénéralo con `.venv\Scripts\python -m tools.build_site`; incluye el árbol `website/` resultante en el commit junto con los cambios de documentación o del sitio. No edites a mano el HTML generado. El flujo de Pages despliega `website/` después de reconstruirlo. Las contribuciones deben limitar las afirmaciones a funciones verificadas en el código y las pruebas; el plan del proyecto no es una lista de funciones disponibles.

## Estructura

Consulta [architecture.md](architecture.md). La regla que más ayuda a quienes empiezan: `core/` solo puede usar la biblioteca estándar y cada capa solo puede importar aquello que permite `tests/test_architecture.py`.

## Recorrido por un módulo

Añadir una función suele implicar, en este orden:

1. `core/`: la lógica del dominio, con sus pruebas unitarias y de propiedades.
2. `services/`: el caso de uso que la compone, con implementaciones falsas en las pruebas.
3. `adapters/`: el hardware real o programa externo, con pruebas de contrato frente a la implementación falsa.
4. `ui/`: los widgets, probados en modo offscreen.
5. `docs/` y `CHANGELOG.md`.

## Crear los paquetes para Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Genera la carpeta de PyInstaller, el archivo zip portátil, el instalador de Inno Setup y el paquete MSIX; cada uno se comprueba con `--self-test` del programa empaquetado.
