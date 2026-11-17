# Développement

## Configuration

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(Sous Linux et macOS : `.venv/bin/pip`.)

Python 3.12 ou ultérieur. Tout s’installe dans `.venv` ; rien n’est installé dans Python système.

## Lancement

```
.venv\Scripts\python -m euterpes
```

## Vérifications

Exécutez toutes ces vérifications avant chaque commit ; l’intégration continue exécute exactement la même série.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest : tests unitaires, de propriétés (Hypothesis), de référence, d’architecture et de contrat, avec couverture des branches (seuil : 85 % au total, 90 % dans `core`).
- ruff : analyse statique avec règles de docstrings et complexité maximale de 10 par fonction.
- mypy : mode strict sur `euterpes/core` et `euterpes/services`.

Marqueurs : les tests `lilypond` ne s’exécutent que si LilyPond est installé ; les tests `hardware` nécessitent un véritable périphérique et ne s’exécutent qu’avec la sélection `-m hardware`.

La source de la documentation se trouve dans `docs/` et le site statique Rational Web est généré à partir de ces pages Markdown. Régénérez-le avec `.venv\Scripts\python -m tools.build_site` ; incluez l’arborescence `website/` résultante dans les commits liés à la documentation ou au site. Ne modifiez pas le HTML généré à la main. Le workflow Pages déploie `website/` après l’avoir reconstruit. Les contributions doivent limiter leurs affirmations aux fonctions vérifiées dans le code et les tests ; le plan du projet n’est pas une liste de fonctions disponibles.

## Organisation

Voir [architecture.md](architecture.md). La règle essentielle pour les nouveaux contributeurs : `core/` utilise uniquement la bibliothèque standard, et chaque couche ne peut importer que ce qu’autorise `tests/test_architecture.py`.

## Parcours d’un module

L’ajout d’une fonction touche généralement, dans l’ordre :

1. `core/` — logique métier, avec ses tests unitaires et de propriétés.
2. `services/` — cas d’utilisation qui la compose, avec des substituts dans les tests.
3. `adapters/` — matériel réel ou programme externe, avec des tests de contrat face au substitut.
4. `ui/` — widgets, testés en mode hors écran.
5. `docs/` et `CHANGELOG.md`.

## Construction des paquets Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Produit le dossier PyInstaller, l’archive zip portable, l’installateur Inno Setup et le paquet MSIX, chacun vérifié au moyen de `--self-test` du programme empaqueté.
