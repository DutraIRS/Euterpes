# Desenvolvimento

## Configuração

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(No Linux e macOS: `.venv/bin/pip`.)

Python 3.12 ou posterior. Tudo é instalado dentro de `.venv`; nada é instalado no Python do sistema.

## Executar

```
.venv\Scripts\python -m euterpes
```

## Verificações

Execute tudo isto antes de cada commit; a CI executa exatamente o mesmo conjunto.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: testes unitários, de propriedades (Hypothesis), golden, de arquitetura e de contrato, com cobertura de ramificações (meta: 85% no total, 90% em `core`).
- ruff: lint com regras de docstrings e limite de complexidade 10 por função.
- mypy: modo estrito, em `euterpes/core` e `euterpes/services`.

Marcadores: testes `lilypond` só são executados onde o LilyPond está instalado; testes `hardware` exigem um dispositivo real e só são executados quando selecionados com `-m hardware`.

A fonte da documentação fica em `docs/`, e o site estático Rational Web é gerado a partir dessas páginas Markdown. Regenere-o com `.venv\Scripts\python -m tools.build_site`; inclua a árvore `website/` resultante no commit junto com alterações na documentação ou no site. Não edite HTML gerado manualmente. O fluxo de trabalho do Pages implanta `website/` após reconstruí-lo. As contribuições devem limitar as afirmações aos recursos verificados no código e nos testes; o plano do projeto não é uma lista de funcionalidades.

## Estrutura

Consulte [architecture.md](architecture.md). A regra que mais pega novos colaboradores: `core/` usa somente a biblioteca padrão, e cada camada só pode importar aquilo que `tests/test_architecture.py` permite.

## Percurso por um módulo

Em geral, adicionar um recurso envolve, nesta ordem:

1. `core/` — lógica do domínio, com testes unitários e de propriedades.
2. `services/` — caso de uso que a compõe, com dublês nos testes.
3. `adapters/` — hardware real ou programa externo, com testes de contrato comparados ao dublê.
4. `ui/` — widgets, testados em modo offscreen.
5. `docs/` e `CHANGELOG.md`.

## Compilar os pacotes do Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Produz a pasta do PyInstaller, o ZIP portátil, o instalador Inno Setup e o pacote MSIX, cada um verificado pelo `--self-test` do programa empacotado.
