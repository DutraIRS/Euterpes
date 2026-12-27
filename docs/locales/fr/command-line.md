# Ligne de commande

`euterpes-cli` fait sans fenêtre ce que le programme fait avec une fenêtre. Il est installé à côté d'`Euterpes.exe` (et sous le nom `euterpes-cli` avec `pip install`) et sert aux scripts et au traitement par lots : vérifier un dossier de partitions, convertir une série de fichiers MusicXML ou générer l'audio d'une bibliothèque.

```
euterpes-cli check piece.ly                      # problèmes ; code de sortie 1 s'il y en a
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MEI, ABC, MIDI, LaTeX, numérisation ou enregistrement
euterpes-cli convert take.mp3 -o take.musicxml   # un format vers n'importe quel autre, via LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # le son (.wav, .flac, .mp3 ou .ogg) ; ajoutez --soundfont your.sf2 pour le vôtre
euterpes-cli --json check *.ly                   # réponses JSON, pour les scripts
euterpes-cli info piece.ly                       # titres, chiffrage de mesure, tonalité, tempo, durée, chaque portée
euterpes-cli transpose piece.ly --to Bb -o b.ly  # vers une tonalité, ou --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # une portée comme partition ; sans --staff, les liste
euterpes-cli library list                        # la bibliothèque, avec ses dossiers
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## Commandes

- **check** lit chaque partition et liste ce qu'il n'a pas compris, avec la ligne et la colonne. Avec `--left-out`, il liste aussi, sans en faire échouer la vérification, les réglages et commandes que le texte conserve mais que la partition n'affiche ni ne joue. Les éléments conservés mais non dessinés par le lecteur ne sont pas des problèmes. Une commande inconnue est un avertissement, sauf si le fichier inclut (`\include`) un autre fichier qui pourrait la définir. L'appel d'une des [commandes muettes](score-text.md#silent-commands) propres à Euterpes dans un fichier sans le bloc qui les définit est un avertissement : LilyPond ne pourrait pas exécuter ce fichier.
- **convert** importe un fichier d'un autre type et écrit du texte LilyPond dans `-o` ou sur la sortie standard ; si `-o` désigne un autre format (`.musicxml`, `.mid`, `.pdf`, `.mp3`, ou tout format pris en charge par `export`), la musique y est ensuite convertie. `--piece N` choisit un fragment d'un fichier LaTeX qui en contient plusieurs, un air d'un recueil ABC, une pièce d'un fichier MEI ou une partie d'un PDF qui en imprime plusieurs. Les numérisations (PDF, PNG, JPG, TIFF, SVG) sont lues par [homr](https://github.com/liebharc/homr), fourni avec Euterpes ; les enregistrements (WAV, MP3, FLAC, Ogg) sont transcrits en une seule voix. Un fichier exporté par Euterpes restitue exactement sa partition ([la copie qu'il contient](import-export.md#une-copie-de-la-partition-dans-chaque-fichier)). Pour une numérisation, les mesures à comparer avec la page sont nommées (`doubtful_bars` avec `--json`), ainsi que les pages dont aucune musique n'a été lue (`unread_pages`) et ce qui manque à une page quand le lecteur de ses mots ou de l'un de ses signes a échoué (`left_out` : la page et ce qui manque), quel que soit le format désigné par `-o` ; s'il désigne un autre format que LilyPond, ce que ce format ne peut pas contenir est aussi indiqué (`loses`).
- **export** écrit une image (`.pdf`, `.png`, `.jpg`, `.svg`), du MIDI, de l'audio (`.wav`, `.flac`, `.mp3`, `.ogg`), du MusicXML (`.musicxml` ou `.xml`) ou une copie du texte, selon l'extension de `-o`. Le fichier contient une copie de la partition sauf avec `--no-copy` ; les éléments que le format ne peut pas contenir sont signalés sur la sortie d'erreur (sous `"loses"` avec `--json`). Un PDF contient toutes les partitions d'un `\book`, l'une après l'autre, sur la feuille et avec les marges que fixe le `\paper` du fichier ; les autres formats prennent la première. Les images sont produites par le graveur propre au programme ; avec `--engraver lilypond`, un `.pdf`, `.png` ou `.svg` est gravé par [LilyPond](lilypond.md) à la place (fournissez `--lilypond CHEMIN` s'il n'est pas dans le PATH). Une image de plusieurs pages est écrite sous la forme `nom-1`, `nom-2`, etc.
- **render** écrit l'interprétation dans un fichier WAV 16 bits, dans un fichier FLAC aux mêmes échantillons occupant environ moitié moins de place lorsque `-o` se termine par `.flac`, dans un MP3 mono à 192 kbit/s et 44,1 kHz lorsqu'il se termine par `.mp3`, ou en Ogg Vorbis lorsqu'il se termine par `.ogg`. Le MP3 nécessite l'encodeur `lameenc` et l'Ogg le paquet `soundfile`, fournis avec le programme ; s'il en manque un, la commande le signale et sort avec le code 1. `--soundfont FICHIER.sf2` utilise votre propre [soundfont](soundfonts.md) (`--preset BANQUE:PROGRAMME`, le premier par défaut) ; un fichier inutilisable est signalé et provoque un code 1.
- **info** décrit le contenu d'une partition : titre et compositeur, nombre de mesures, chiffrages de mesure, tonalité, indications de tempo, durée en secondes, nombre de problèmes dans le texte et, pour chaque portée, nom, notes la plus grave et la plus aiguë et, si elle porte le nom d'un instrument, nombre de notes hors de son étendue.
- **transpose** écrit la partition transposée `--to` vers une tonalité (`D`, `Bb`, `F#m`, `c minor`) ou selon un `--interval` : qualité et nombre, vers le haut ou le bas, comme `"up M3"`, `"down P5"`, `+m2` ou `--interval=-A4` (P juste, M majeur, m mineur, A augmenté, d diminué). Les armures changent aussi ; tout le reste du texte est conservé tel quel.
- **part** liste les portées d'une partition ou, avec `--staff` et le numéro ou le nom d'une portée, écrit celle-ci comme partition autonome : le texte sans les autres portées, avec ses liaisons, paroles et en-tête conservés, comme le fait *Extraire la partie* de l'onglet Instruments.
- **library** agit sur la [bibliothèque](library.md), celle du programme, sauf si `--root DOSSIER` en désigne une autre. `list` affiche chaque pièce dans ses dossiers ; `add FICHIER` ajoute un `.ly` ou tout ce que `convert` lit, avec son PDF, son MIDI et son audio ; `--folder` place la pièce (`romantic/chopin`, en kebab-case) et `--title` ainsi que `--composer` remplacent les informations du fichier ; `move PIECE-OU-DOSSIER DANS` déplace une pièce (d'après son slug) ou un dossier, `/` désignant la racine ; `render-audio` régénère l'audio de chaque pièce.

`--version` affiche la version et quitte. `--json` précède la commande. Une commande qui écrit un fichier répond par un objet tel que `{"ok": true, "written": "piece.pdf"}` ; `info`, `part` sans `--staff` et `library list` répondent avec ce qu'ils ont trouvé, et `check` avec les problèmes de chaque fichier. Un échec donne `{"ok": false, "error": "..."}`.

## Codes de sortie

| Code | Signification |
|---|---|
| 0 | Tout s'est bien passé. |
| 1 | Une partition a des problèmes, un fichier manque ou n'a pas pu être créé. |
| 2 | Les arguments étaient incorrects. |

Rien n'est envoyé : la ligne de commande ne lit et n'écrit que les fichiers indiqués.
