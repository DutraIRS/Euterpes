# Architecture

Euterpes comporte cinq couches ; un test (`tests/test_architecture.py`) fait échouer la compilation lorsqu’un import enfreint une règle.

```text
ui/         Widgets Qt. Le seul paquet qui importe les widgets de PySide6.
services/   Cas d'usage sans Qt : le document ouvert, la lecture, l'exercice, l'enregistrement, l'import.
adapters/   Matériel et programmes externes : carte son, ports MIDI, LilyPond, homr, MP3, Ogg.
dsp/        Traitement du signal avec numpy : voix du synthétiseur, soundfonts, clics, détection de hauteur.
core/       Le domaine en Python pur, bibliothèque standard seule : le sous-ensemble de LilyPond, le
            modèle de partition, le temps, la mise en page de la gravure, la logique d'exercice et les ports.
```

- `core` importe uniquement la bibliothèque standard.
- `dsp` importe numpy et `core`.
- `adapters` importent leur bibliothèque tierce, `core` et `dsp` ; jamais Qt.
- `services` importent uniquement `core`. Ils reçoivent les adaptateurs en arguments du constructeur.
- `ui` peut tout importer. Rien n’importe `ui`, à l’exception de `app.py`, la racine de composition, de `__main__.py`, et de `cli.py` avec `cli_tools.py`, qui peignent des images hors écran avec le peintre du moteur de gravure.
- `mobile.py`, la façade de l’application Android, et ses parties `mobile_*.py` importent `core`, `dsp`, `services`, `paths` et `i18n`, `omr_worker` avec homr pour la numérisation à l’appareil photo, et latex2mathml pour les blocs LaTeX ; jamais Qt ni `ui`.

Chaque dépendance externe (l’horloge, la carte son, le port MIDI, le synthétiseur, le moteur de gravure pour l’impression, les moteurs de reconnaissance, l’encodeur MP3) est un petit `Protocol` dans `core/ports.py`, avec un substitut dans les tests. C’est ce qui permet de tester tout le programme sans matériel.

Trois règles façonnent le code :

1. **Le texte fait foi.** Une partition est un fichier `.ly`. Les modifications faites sur la portée sont des fonctions pures qui renvoient des modifications du texte (`core/lilypond/note_edits.py`, `editing.py`) ; le modèle de partition n’est jamais modifié puis réécrit.
2. **Un temps exact.** Les positions et durées écrites sont des `Fraction` de ronde. Elles ne deviennent des secondes en flottant qu’à la périphérie.
3. **Des ports, pas du matériel.** Un port est ajouté en même temps que son premier utilisateur.

Les décisions qui sous-tendent cette structure figurent dans les [journaux de décisions](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr) : la pile (ADR 1), les couches (ADR 2), le texte comme source unique de vérité (ADR 3), les deux moteurs de gravure (ADR 4), l’horloge unique (ADR 5), le format de partition qui reste LilyPond (ADR 6), Android avec Chaquopy (ADR 7), la lecture rendue d’abord (ADR 8), la lecture et la modification (ADR 9), les ajouts au texte de la partition (ADR 10) et un seul cœur pour toutes les plateformes (ADR 11).

## Les modules du cœur

| Module | Rôle |
|---|---|
| `core/pitch.py`, `duration.py` | Hauteurs orthographiées, tonalités, intervalles ; durées en fractions exactes |
| `core/model.py` | Modèle de partition : événements, voix, portées, mesures, reprises |
| `core/lilypond/` | Lexeur, analyseur, interpréteur, module d’écriture, modifications du texte, document |
| `core/editing/` | Les outils de la portée sous forme de simples données, partagés par l’ordinateur et Android : outils activés, sélections, placements, actions sur les mesures |
| `core/bars.py`, `timing.py` | Découpage du temps en mesures ; carte de tempo, ordre de lecture |
| `core/playback.py` | De la partition aux notes sonores minutées |
| `core/metronome.py`, `transport.py`, `looping.py` | Clics et décompte ; lecture, déplacement, tempo ; boucle et accélération progressive |
| `core/engraving/`, `engraved.py` | Mise en page du moteur de gravure en direct ; résultat gravé par LilyPond |
| `core/practice/` | Notes attendues, suiveurs, évaluation, calibration, statistiques des points faibles, suggestions |
| `core/exercises/` | La musique des exercices (plans de phrase, rythmes, mélodies) et la correction de la dictée |
| `core/recording.py`, `transcription.py` | Notes jouées en direct, transformées en partition ; la voix unique entendue dans un enregistrement, mise par écrit |
| `core/importers/`, `core/exporters/` | MusicXML, MEI, ABC, MIDI et LaTeX en entrée, avec les réparations dont a besoin une page numérisée ; MusicXML en sortie |
| `core/carrier.py` | La copie de la partition dans chaque fichier exporté |
| `core/latex_page.py` | Un bloc LaTeX sous forme de page web avec MathML, pour un téléphone sans TeX |
| `core/instruments.py`, `tuning.py` | Étendues des instruments ; calculs et cordes de l’accordeur |
| `core/library.py` | Métadonnées des pièces de la bibliothèque |
| `core/midifile.py` | Écriture minimale de fichiers MIDI standard |

## Les autres couches

| Couche | Exemples |
|---|---|
| `dsp/` | `synth.py` (voix intégrées), `sf2.py` et `soundfont.py` (fichiers SoundFont 2), `switching.py`, `offline.py` (rendu en échantillons), `flac.py` (export FLAC, avec numpy seulement), `pitch.py` (YIN), `click.py`, `woodblock.py` (le son du jeu de rythme) |
| `adapters/` | `audio.py` (carte son), `midi.py`, `lilypond.py`, `omr.py` (homr, exécuté par `omr_worker.py` dans un processus à part ; les modules `omr_*.py` à côté du worker dans `euterpes/`, environ quatre-vingts, lisent ou corrigent chacun une chose d’une page, comme ses mots, ses soufflets ou sa pédale), `mp3.py` (LAME), `ogg.py` (Ogg Vorbis, via soundfile), `sound_files.py` (enregistrements, via miniaudio), `updates.py`, `downloads.py` (soundfonts et Tectonic, vérifiés par SHA-256) |
| `services/` | `session.py`, `player.py`, `render_playback.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (le câblage ; `window_parts.py` construit ses parties, les fichiers `*_controller.py` portent ses fonctionnalités), les pages, `exercises.py` (les onglets des exercices), `staff_editor.py` (des gestes sur la portée aux modifications du texte), `score_view.py`, `theme.py`, `tutorial.py` |

L’état modifiable vit dans quelques services ; le modèle de `core` est figé (dataclasses avec `slots`).
