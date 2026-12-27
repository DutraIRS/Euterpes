# Développement

## Configuration

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(Sous Linux et macOS : `.venv/bin/python`.) Python 3.12 ou ultérieur. Tout s’installe dans `.venv` ; rien ne va dans le Python du système.

Pour importer des numérisations depuis l’arborescence des sources, lancez une fois `.venv\Scripts\python tools\fetch_engines.py` : il télécharge dans `engines/homr` les trois modèles avec lesquels homr lit la musique et les trois avec lesquels RapidOCR lit les mots, chacun refusé si son SHA-256 ne correspond pas. Les scripts d’empaquetage le lancent avant de construire.

Sous Linux, deux paquets système doivent être installés d’abord : les en-têtes ALSA, car `python-rtmidi` n’a pas de
wheel Linux et se compile pendant l’installation, et PortAudio pour le son (Debian et Ubuntu :
`sudo apt install libasound2-dev libportaudio2`). `bash packaging/build-linux.sh` construit le dossier
de l’application, le `.tar.gz` et le `.deb` ; `packaging/make_appimage.sh` transforme le dossier en AppImage.

## Lancement

```
.venv\Scripts\python -m euterpes            # the app
.venv\Scripts\python -m euterpes piece.ly   # open a file
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` vérifie, sans fenêtre, que chaque partie s’importe et fonctionne. La construction l’exécute sur le programme empaqueté.

## Vérifications

Exécutez toutes ces vérifications avant chaque commit ; l’intégration continue exécute exactement la même série.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest** : tests unitaires, de propriétés (Hypothesis), de référence, d’architecture et de contrat, avec couverture des branches (seuil : 85 %, et 90 % pour `euterpes/core`). Les tests reflètent le paquet : `tests/core/test_model.py` pour `core/model.py`. Les constructeurs de partitions partagés sont dans `tests/builders.py` ; les substituts des ports, dans `tests/fakes.py`. Les tests d’interface s’exécutent hors écran.
- **ruff** : analyse statique avec règles de docstrings (style Google) et complexité maximale de 10 par fonction.
- **mypy** : mode strict sur `euterpes/core`, `euterpes/services` et `euterpes/mobile.py`.

La CI vérifie aussi les dépendances à la recherche de vulnérabilités connues (`pip-audit`), et construit l’application Android avec ses tests unitaires Kotlin (voir [Euterpes sur Android](android.md#compilation)).

Marqueurs : `-m "not lilypond"` saute les tests qui ont besoin de LilyPond ; `-m hardware` n’exécute que les tests qui ont besoin d’un véritable périphérique.

`tests/test_architecture.py` fait respecter les couches. Exécutez-le après l’ajout de tout import.

### Vérifier dans la vraie fenêtre, pas seulement dans les tests

Une suite au vert prouve peu de chose sur ce qu’une personne voit : beaucoup de tests d’interface vérifient des nombres, pas l’écran. Une fonctionnalité compte comme opérationnelle une fois qu’elle a été pilotée dans la vraie fenêtre et regardée.

- **Des captures hors écran lisibles** demandent à la fois `QT_QPA_PLATFORM=offscreen` et `QT_QPA_FONTDIR=C:/Windows/Fonts` ; sans la seconde, chaque lettre est un carré vide.
- **Ne touchez jamais à vos propres préférences :** définissez `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` et `LOCALAPPDATA=<scratch>/local` avant d’importer Qt. La suite de tests et `tools/screenshots.py` le font déjà.
- **Pilotez-la comme le ferait une personne :** construisez `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`, affichez-la et utilisez les clics et touches de `QTest` sur les vrais widgets. Faites avancer la lecture avec `clock.advance(dt)` et `window._tick()`. Relisez le texte de la session et ce qu’on a demandé à `RecordingSynth` de jouer, puis sauvegardez `window.grab()` et regardez-la.
- **Essayez les cas limites :** deux portées, accords, silences, liaisons de prolongation, n-olets, la première et la dernière note, les modes page, défilement et suivi, le zoom, un autre thème, une grande pièce de la bibliothèque, Annuler et Rétablir.

## Ce qui est sur le disque

Figé à la 0.9.0, la première bêta : chaque version ultérieure lit ces fichiers, et un changement demande une migration.
`tests/test_formats.py` échoue quand l’un d’eux se casse.

| Quoi | Où | Version |
|---|---|---|
| Une partition | un fichier `.ly` | celle de LilyPond |
| Une pièce de la bibliothèque | `metadata.json` à côté de la partition, dans un dossier nommé d’après la pièce | `format`, 1 (un fichier sans ce champ vaut 1) ; les champs ajoutés par d’autres sont conservés |
| Une séance enregistrée | `take.json` et `microphone.wav` | `format`, 1 |
| Historique d’exercice | `practice-progress.json` | `version`, 1 ; le fichier d’une version ultérieure est laissé tel quel, un fichier illisible est renommé `.unreadable` |
| Préférences | QSettings : les clés de `euterpes/settings.py` | aucune clé retirée ni changée de type |

Les partitions, les métadonnées et l’historique d’exercice sont écrits avec `core.files.write_safely` : en entier ou
pas du tout.

## Outils

| Outil | Rôle |
|---|---|
| `tools/screenshots.py <folder>` | Rend chaque page du vrai programme, en clair et en sombre, en fichiers PNG. |
| `tools/build_site.py` (`python -m tools.build_site`) | Rend `docs/` et le site web dans `website/`. |
| `tools/fetch_engines.py` | Les modèles de homr et de son lecteur de texte, épinglés par SHA-256, dans `engines/`. |
| `tools/accuracy/benchmark.py train` (ou `test --at COMMIT`) | Lit le banc d'essai de l'import de musique imprimée : un jeu d'entraînement et un jeu de test (`tools/accuracy/benchmark.json`), chacun fait de numérisations d'éditions réelles, de pièces synthétiques et de PDF de Mutopia, ces deux derniers lus à la fois comme numérisation et d'après les signes du PDF lui-même. Chaque pièce est lue dans un processus à part et conservée dès qu'elle est lue : une exécution interrompue reprend où elle en était. `--at COMMIT` lit avec le programme d'un commit, `--compare` met deux colonnes côte à côte, pièce par pièce. Le jeu de test est fermé : il n'est lu que pour une version, avec un programme commité, et aucune de ses pièces n'est nommée. |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | Une pièce ou un genre de pièce du jeu d'entraînement, avec ce que la lecture a manqué ou inventé. |
| `tools/accuracy/accuracy_table.py` | Affiche les derniers chiffres de chaque colonne, conservés dans `ACCURACY-TABLE.csv` : une exécution de `benchmark.py` y inscrit chaque colonne qu'elle lit. |
| `tools/accuracy/release_record.py VERSION RUN` | Publie ce que lit une version : `tools/accuracy/releases/VERSION.json` et `ACCURACY.md`. Il refuse quand un chiffre est plus bas que dans la version précédente. |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | De nouvelles pièces pour le banc d'essai : de la musique composée au hasard à partir d'une graine et gravée par LilyPond, pour éprouver le lecteur sur des pièces sur lesquelles il n'a jamais été corrigé. |
| `tools/i18n.py extract`, `check`, `merge`, `rename` | Rassemble le texte de l’interface dans `messages.json` ; signale les traductions manquantes, périmées et cassées ; ajoute les traductions d’un fichier JSON ; garde les traductions d’un texte reformulé. |
| `tools/make_icon.py`, `make_smufl_subset.py` | L’icône et le sous-ensemble de la police musicale. |

La documentation se trouve dans `docs/` ; les traductions dans `docs/locales/<code>/`. Le site est généré, et reconstruit à partir de `docs/` à chaque changement de `main` (`.github/workflows/pages.yml`) ; tant que la version de `main` n'est pas publiée, il attend, et sa publication le reconstruit. Ne modifiez pas le HTML généré à la main, et incluez le `website/` reconstruit dans les commits qui changent la documentation. Limitez les affirmations à ce que montrent le code et les tests.

## Construction des paquets Windows

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Cela exécute les tests, construit le dossier PyInstaller, l’archive zip portable (`dist\Euterpes-Portable.zip`) et l’installateur Inno Setup (`dist\Euterpes-Setup.exe`, qui demande Inno Setup 6), puis exécute le `--self-test` du programme empaqueté. `euterpes-cli.exe` est aussi livré à côté d’`Euterpes.exe`.

## Tester l’installateur

Après la construction :

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

Le script ne touche jamais à votre propre Euterpes. Il construit un installateur de test à partir de `dist\Euterpes` sous un autre nom (*EuterpesProbe* : sa propre entrée de désinstallation, sa clé de réglages et son dossier de données), l’installe en silence dans un dossier temporaire, exécute l’autotest du programme installé avec ses réglages dans ce dossier, vérifie le raccourci du menu Démarrer et l’entrée de désinstallation, désinstalle, puis vérifie qu’il ne reste rien d’autre que ce qui devait rester. Avec `-DeleteData`, le désinstallateur supprime une bibliothèque jetable, les réglages de l’installateur de test et son dossier de données. Avec `-Interactive`, la désinstallation passe par les propres fenêtres du désinstallateur : `packaging\test_data_form.py` répond à « supprimer complètement ? », vérifie que le formulaire des données s’ouvre avec sa case décochée, la coche pour `-DeleteData`, appuie sur OK, sauvegarde l’image du formulaire et ferme le message final. Il envoie des messages de fenêtre et ne bouge jamais la souris, même si les fenêtres s’affichent un instant. À la fin, le script compare vos vrais réglages à une copie prise au début et échoue s’ils ont changé. Le journal et l’image du formulaire restent dans le dossier temporaire. `-Soundfont light|standard|best` teste aussi le téléchargement d’une soundfont.

## Parcours d’un module

L’ajout d’une fonctionnalité touche généralement, dans l’ordre :

1. `core/` : la logique métier, avec des tests unitaires et de propriétés.
2. `services/` : le cas d’utilisation qui la compose, avec des substituts dans les tests.
3. `adapters/` : le matériel réel ou le programme, avec des tests de contrat face au substitut.
4. `ui/` : les widgets, testés hors écran.
5. `docs/` et `CHANGELOG.md`.

Voir [Architecture](architecture.md).
