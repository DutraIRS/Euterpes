# Architecture

Euterpes comporte cinq couches ; un test (`tests/test_architecture.py`) fait échouer la compilation lorsqu’un import enfreint une règle.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, OMR engines.
dsp/        Signal processing with numpy: synthesiser voices, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` importe uniquement la bibliothèque standard.
- `dsp` importe numpy et `core`.
- `adapters` importent leur bibliothèque tierce, `core` et `dsp` ; jamais Qt.
- `services` importent uniquement `core`. Ils reçoivent les adaptateurs en arguments du constructeur.
- `ui` peut tout importer. Rien n’importe `ui`, à l’exception de `app.py`, la racine de composition.

Chaque dépendance externe — horloge, carte son, port MIDI, synthétiseur, moteur de gravure imprimée, moteurs de reconnaissance — est représentée par un petit `Protocol` dans `core/ports.py`, avec un substitut dans les tests. Cela permet de tester tout le programme sans matériel et de le porter en réécrivant uniquement `adapters/` et `ui/`.

Les décisions qui sous-tendent cette structure figurent dans les [dossiers de décision](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr) : la pile (ADR 1), les couches (ADR 2), le texte comme source unique de vérité (ADR 3), les deux moteurs de gravure (ADR 4) et l’horloge unique (ADR 5).

## Les modules du cœur

| Module | Rôle |
|---|---|
| `core/pitch.py` | Hauteurs orthographiées, intervalles, armures, numéros MIDI |
| `core/duration.py` | Durées notées sous forme de fractions exactes d’une ronde |
| `core/model.py` | Modèle de partition : événements, voix, portées, mesures, reprises |
| `core/bars.py` | Découpage du temps écrit en mesures |
| `core/timing.py` | Carte de tempo, ordre de lecture, mesures et temps |
| `core/playback.py` | Conversion de la partition en notes sonores minutées |
| `core/metronome.py` | Grilles de clics, décompte, tempo par tapotement |
| `core/transport.py` | Lecture, pause, déplacement, boucle, facteur de tempo, maintien |
| `core/midifile.py` | Écriture minimale de fichiers MIDI standard |
| `core/lilypond/` | Lexeur, analyseur, interpréteur, écrivain, modifications, document |
| `core/engraving/` | Mise en page du moteur de gravure en direct |
| `core/practice/` | Notes attendues, suiveurs, évaluation, segmentation |
