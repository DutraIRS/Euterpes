# Architecture

Euterpes comporte cinq couches ; un test (`tests/test_architecture.py`) fait échouer la compilation lorsqu’un import enfreint une règle.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, recording, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, homr, MP3.
dsp/        Signal processing with numpy: synthesiser voices, soundfonts, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` importe uniquement la bibliothèque standard.
- `dsp` importe numpy et `core`.
- `adapters` importent leur bibliothèque tierce, `core` et `dsp` ; jamais Qt.
- `services` importent uniquement `core`. Ils reçoivent les adaptateurs en arguments du constructeur.
- `ui` peut tout importer. Rien n’importe `ui`, à l’exception de `app.py`, la racine de composition, et de `cli.py`, qui peint des images hors écran avec le peintre du moteur de gravure.

Chaque dépendance externe (l’horloge, la carte son, le port MIDI, le synthétiseur, le moteur de gravure pour l’impression, les moteurs de reconnaissance, l’encodeur MP3) est un petit `Protocol` dans `core/ports.py`, avec un substitut dans les tests. C’est ce qui permet de tester tout le programme sans matériel.

Trois règles façonnent le code :

1. **Le texte fait foi.** Une partition est un fichier `.ly`. Les modifications faites sur la portée sont des fonctions pures qui renvoient des modifications du texte (`core/lilypond/note_edits.py`, `editing.py`) ; le modèle de partition n’est jamais modifié puis réécrit.
2. **Un temps exact.** Les positions et durées écrites sont des `Fraction` de ronde. Elles ne deviennent des secondes en flottant qu’à la périphérie.
3. **Des ports, pas du matériel.** Un port est ajouté en même temps que son premier utilisateur.

Les décisions qui sous-tendent cette structure figurent dans les [journaux de décisions](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr) : la pile (ADR 1), les couches (ADR 2), le texte comme source unique de vérité (ADR 3), les deux moteurs de gravure (ADR 4) et l’horloge unique (ADR 5).

## Les modules du cœur

| Module | Rôle |
|---|---|
| `core/pitch.py`, `duration.py` | Hauteurs orthographiées, tonalités, intervalles ; durées en fractions exactes |
| `core/model.py` | Modèle de partition : événements, voix, portées, mesures, reprises |
| `core/lilypond/` | Lexeur, analyseur, interpréteur, module d’écriture, modifications du texte, document |
| `core/bars.py`, `timing.py` | Découpage du temps en mesures ; carte de tempo, ordre de lecture |
| `core/playback.py` | De la partition aux notes sonores minutées |
| `core/metronome.py`, `transport.py`, `looping.py` | Clics et décompte ; lecture, déplacement, tempo ; boucle et accélération progressive |
| `core/engraving/`, `engraved.py` | Mise en page du moteur de gravure en direct ; résultat gravé par LilyPond |
| `core/practice/` | Notes attendues, suiveurs, évaluation, calibration, statistiques des points faibles, suggestions |
| `core/exercises/` | La musique des exercices (plans de phrase, rythmes, mélodies) et la correction de la dictée |
| `core/recording.py` | Notes jouées en direct, transformées en partition |
| `core/importers/`, `core/exporters/` | MusicXML, MIDI, LaTeX en entrée ; MusicXML en sortie |
| `core/instruments.py`, `tuning.py` | Étendues des instruments ; calculs et cordes de l’accordeur |
| `core/library.py` | Métadonnées des pièces de la bibliothèque |
| `core/midifile.py` | Écriture minimale de fichiers MIDI standard |

## Les autres couches

| Couche | Exemples |
|---|---|
| `dsp/` | `synth.py` (voix intégrées), `sf2.py` et `soundfont.py` (fichiers SoundFont 2), `switching.py`, `offline.py` (rendu en échantillons), `flac.py` (export FLAC, avec numpy seulement), `pitch.py` (YIN), `click.py`, `woodblock.py` (le son du jeu de rythme) |
| `adapters/` | `audio.py` (carte son), `midi.py`, `lilypond.py`, `omr.py` (homr, exécuté par `omr_worker.py` dans un processus à part), `mp3.py` (LAME), `ogg.py` (Ogg Vorbis, via soundfile), `updates.py` |
| `services/` | `session.py`, `player.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (le câblage ; `window_parts.py` construit ses parties, les fichiers `*_controller.py` portent ses fonctionnalités), les pages, `exercises.py` (les onglets des exercices), `staff_editor.py` (des gestes sur la portée aux modifications du texte), `score_view.py`, `theme.py`, `tutorial.py` |

L’état modifiable vit dans quelques services ; le modèle de `core` est figé (dataclasses avec `slots`).
