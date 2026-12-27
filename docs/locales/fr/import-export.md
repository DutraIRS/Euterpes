# Import et export

## Importer

*Fichier ▸ Importer…* (**Ctrl+I**) ou **Importer** dans la barre d'outils. Le résultat s'ouvre comme une **nouvelle partition non sauvegardée**, sous forme de texte LilyPond. Sauvegardez-la pour la conserver. Si la partition ouverte comporte des modifications non sauvegardées, Euterpes demande d'abord confirmation.

Vous pouvez aussi faire glisser un fichier depuis l'Explorateur ou un gestionnaire de fichiers sur la fenêtre : un fichier LilyPond s'ouvre, et tout autre fichier du tableau ci-dessous est importé.

| Vous importez | Types de fichier | Remarques |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (compressé) | Lecture directe. |
| MEI | `.mei` ou `.xml` | Les portées, notes, accords, silences, altérations, liaisons de prolongation et de phrasé, n-olets, tonalités, clés, chiffrages de mesure, tempo, nuances, soufflets, articulations, mots, paroles, reprises et fins de reprise. Chaque `mdiv` est un morceau à part entière. |
| ABC | `.abc` | Tous les airs d'un recueil : titres, compositeur, chiffrage de mesure, durée unitaire, tempo, tonalité et mode, notes, rythmes pointés abrégés (*broken rhythm*), accords, liaisons de prolongation et de phrasé, n-olets, notes d'agrément, décorations, reprises avec fins numérotées, paroles (`w:`) et voix (`V:`), chaque voix sur sa propre portée. Les symboles d'accords et les superpositions de voix (`&`) sont omis. Si le fichier contient plusieurs airs, Euterpes demande *Lequel ?* |
| MIDI | `.mid`, `.midi` | Noté par quantification sur une grille : accords, silences et liaisons à travers les barres de mesure. |
| LilyPond | `.ly`, `.ily` | Le texte d'origine, inchangé. Il doit être en UTF-8. |
| LaTeX | `.tex`, `.lytex` | Le LilyPond contenu dans le document. S'il contient plusieurs morceaux, Euterpes demande *Lequel ?* |
| Un PDF produit par un logiciel de musique | `.pdf` | Lu d'après ses propres signes, en quelques secondes, quand il a été produit par LilyPond, par Sibelius ou par Euterpes. Un PDF qui imprime plusieurs parties l'une après l'autre, chacune sous le titre, demande *Lequel ?* Les autres sont lus comme des numérisations. |
| Une numérisation ou une image de musique imprimée | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Lue par [homr](https://github.com/liebharc/homr). |
| Un enregistrement | `.wav`, `.mp3`, `.flac`, `.ogg` | Une voix transcrite ; voir [Enregistrements](#enregistrements-expérimental). |

Un fichier exporté peut contenir le texte de la partition pour être rouvert : voir [Une copie de la partition dans chaque fichier](#une-copie-de-la-partition-dans-chaque-fichier). Les annotations séparées ne sont pas comprises dans cette copie.

### Numérisations et homr (expérimental)

La musique imprimée est lue par **homr**, programme libre (AGPL) fourni avec Euterpes, accompagné des modèles avec lesquels il lit : rien à installer ni à envoyer sur Internet. Il lit les notes et les signes. Un lecteur de texte, fourni lui aussi (RapidOCR, Apache 2.0, avec ses modèles ; là encore, rien à installer ni à envoyer), lit les mots au-dessus de la première portée de la première page : le titre, le compositeur, un numéro de catalogue, un sous-titre et l'indication de tempo (*Allegretto*). Sur chaque page, il lit aussi les mots écrits au-dessus, au-dessous et entre les portées (*dolce*, *cresc.*, *poco rit.*, *a tempo*) et place chacun à la note où il commence. Euterpes trouve aussi les soufflets, crescendo et decrescendo, et place chacun de la note où il commence à la note où il finit, même d'une ligne à la suivante. Il lit aussi la pédale forte : *Ped.* là où elle s'enfonce et l'étoile là où elle se relève. Il lit aussi les doigtés, les chiffres placés au-dessus et au-dessous des notes, et donne chacun à sa note, au-dessus ou au-dessous d'elle ; un numéro de mesure ou de page n'est pas pris pour un doigté. Les phrases imprimées sous la musique, ses notes de bas de page, sont placées après elle comme texte, et une consigne imprimée au-dessus de la première portée, avant elle : ce sont des blocs `\markup` dans le fichier, hors du `\score`, tels que LilyPond les imprime. Le pied de la page, la ligne de copyright et le numéro de planche, est laissé de côté. Une page de méthode qui termine un exercice et commence le suivant est lue comme deux partitions, l'une après l'autre dans le fichier comme un livre les imprime, le numéro du nouvel exercice et sa consigne placés entre elles comme blocs `\markup`, le numéro en gras et centré, la consigne justifiée ; la seconde partition porte l'armure, la mesure et les clefs en vigueur, et sa première ligne se tient là où la page l'a. Les lignes de la page sont conservées : chaque ligne de musique après la première commence par un `\break`, et chaque page après la première par un `\pageBreak`, de sorte que la partition est disposée comme l'était la page. Les sortes de barres de mesure sont lues sur la page elles aussi : une double barre, une barre finale et les barres d'une reprise avec leurs points, chacune écrite là où une mesure finit sur elle ; homr lit les reprises et manque la plupart des doubles barres. La mise en page est lue également : la feuille et la taille de portée d'après la résolution de l'image (les pages d'un PDF sont dessinées à 300 ppp ; une image à vous indique sa résolution dans son fichier, ou n'en a pas, et alors seules les distances sur la page sont conservées), les marges d'après les portées, l'endroit où se tient chaque ligne (`line-break-system-details`, avec la distance entre les portées d'une ligne) et celui où se tiennent ses barres de mesure (`\euterpes-bars`, voir [score-text.md](score-text.md)), afin que la partition convertie soit gravée comme l'était la page. Les paroles et les noms des instruments ne sont pas lus depuis une image. (Depuis les sources, `python tools/fetch_engines.py` récupère les modèles.)

Une fenêtre affiche l'avancement. **Continuer en arrière-plan** déplace l'opération dans la barre inférieure, où vous pouvez l'arrêter et où **Ouvrir** attend la fin : la partition ouverte n'est jamais remplacée sans votre accord. Une page prend environ quinze à trente secondes.

Depuis un PDF contenant ses mots sous forme de texte, le titre, le sous-titre, le compositeur et le numéro de catalogue sont également lus. Une ligne *cresc.* ou *dim.* en pointillés, interprétée comme des signes tenuto, est restaurée. Une partie nommée pour une guitare reçoit une clé de sol avec un petit 8, car le son de la guitare est une octave plus bas que ce qui est écrit.

Quand une page a été lue, Euterpes nomme les mesures à comparer avec elle : celles où une portée a un instant sans note ni silence, ce qu'une page imprimée ne laisse jamais, et celles qui contiennent plus que ne le dit la mesure indiquée. Quelque chose y a probablement été mal lu ; une mesure qui n'est pas nommée peut tout de même contenir une erreur.

Le même message dans la barre inférieure nomme les pages qui ont donné moins qu'elles ne contiennent : *Aucune musique n'a été lue à la page 2 de piece.pdf.* pour une page laissée de côté, et *La page 2 de piece.pdf n'a été lue qu'en partie : certains de ses mots ou signes peuvent manquer.* pour une page où un lecteur de ses mots ou de ses signes a échoué.

Un PDF est lu page par page, et les pages lues sont réunies : une page où homr ne trouve pas de musique, comme une page de titre, est laissée de côté, et les autres sont conservées. Les points de staccato sont conservés, sauf un point isolé à l'une ou l'autre extrémité d'une liaison de phrasé, qui est la pointe de la liaison lue à tort comme un point ; un point d'orgue sous une note reste un point d'orgue.

La reconnaissance n'est jamais parfaite, surtout sur une page orchestrale complète. Chaque mesure est contrainte à son chiffrage : une durée mal lue ne gâche que sa propre mesure ; ce qui dépasse est omis et ce qui manque devient un silence. Quand la plupart des mesures d'une section totalisent un autre chiffrage que celui lu, c'est celui-là qui est retenu ; une page imprimée sans barres de mesure garde chaque ligne imprimée entière, sans barres ni chiffrages. Comparez le résultat à la page, corrigez le texte (voir [Écrire de la musique](writing.md)), puis écoutez-le pour repérer les erreurs.

### Enregistrements (expérimental)

Euterpes écoute l'enregistrement comme l'accordeur écoute le microphone et transcrit l'unique voix entendue : hauteur, début et durée de chaque note. Le tempo est déduit de la position des notes et la tonalité des notes elles-mêmes ; les mesures sont à 3/4 lorsque les notes longues et fortes tombent tous les trois temps, sinon à 4/4, depuis la première note (un morceau commençant par une anacrouse nécessite de déplacer les barres). Une note rejouée se distingue d'une note tenue grâce à son attaque. Le résultat est meilleur avec un seul instrument ou chanteur ; accords et instruments simultanés deviennent une seule ligne. Les vingt premières minutes sont transcrites. Le traitement s'effectue sur cet ordinateur, dans la même fenêtre que pour une numérisation : elle montre la part déjà écoutée, **Continuer en arrière-plan** la déplace vers la barre inférieure et **Annuler** l'arrête. MP3, FLAC et Ogg sont décodés par miniaudio, fourni avec le programme (MIT).

### Enregistrer en notation

Vous pouvez aussi jouer un morceau directement. Voir [Enregistrer en notation](recording.md).

## Exporter

Cliquez sur **Exporter** dans la barre d'outils, ou ouvrez *Fichier ▸ Exporter*. Euterpes n'écrit le fichier que là où vous le choisissez.

| Entrée du menu | Résultat |
|---|---|
| Exporter en PDF | La partition gravée par le graveur propre à Euterpes, sur la feuille que fixe le `\paper` du fichier, sinon sur le papier choisi dans Options. |
| Exporter en image PNG | La même, sous forme d'image. |
| Exporter en image JPEG | La même, sous forme d'image JPEG. |
| Exporter en image SVG | La même, sous forme de dessin vectoriel. |
| Exporter en MIDI | L'interprétation en fichier MIDI standard, avec indications de tempo et chiffrages de mesure, afin qu'un autre programme (ou Euterpes lors d'une nouvelle importation) retrouve le chiffrage de mesure et les durées écrites. |
| Exporter en WAV | L'interprétation en audio 16 bits. |
| Exporter en FLAC | Les mêmes échantillons, compressés sans perte dans environ moitié moins de place, par l'encodeur propre au programme. |
| Exporter en MP3 | L'interprétation en MP3 mono 192 kbit/s, 44,1 kHz. |
| Exporter en Ogg Vorbis | L'interprétation en Ogg Vorbis, un format ouvert et léger que lisent les lecteurs libres, environ six fois plus petit que le WAV. |
| Exporter en MusicXML | La partition pour d'autres logiciels de notation. |
| Sauvegarder une copie en LilyPond | Le texte tel quel. |

Lorsque LilyPond est installé, *Exporter en PDF/PNG/SVG avec LilyPond* et l'aperçu avant impression sont aussi disponibles. Voir [Gravure avec LilyPond](lilypond.md).

D'un fichier qui contient plusieurs partitions (`\book`), l'application affiche et exporte la
première ; [`euterpes-cli export`](command-line.md) les imprime toutes dans un PDF.

Les exports ordinaires en PDF, PNG, JPEG et SVG comprennent les annotations visibles. Les
exports et l'aperçu LilyPond ne les comprennent pas ; Euterpes avertit avant de les omettre. Les
autres formats et la copie de la partition intégrée ne conservent pas les annotations. Gardez le
fichier annexe `.annotations.json` de la partition pour pouvoir les modifier de nouveau. Sous
Android, l'avertissement distingue aussi les annotations visibles de celles qui sont modifiables ;
il peut être désactivé dans les options d'export.

### Audio

Les WAV, FLAC, MP3 et Ogg Vorbis sont générés en arrière-plan, avec indication d'avancement, à l'aide du synthétiseur intégré ou de la [soundfont](playback.md#votre-propre-soundfont) choisie. Le FLAC est écrit par le programme lui-même (avec numpy seulement, mono 16 bits, les échantillons exactement tels que le WAV les contient). Le MP3 est encodé par LAME via `lameenc`, et l'Ogg Vorbis par libsndfile via `soundfile` ; tous deux sont fournis avec le programme (LGPL, indiqués dans `THIRD_PARTY_NOTICES.md`), et s'il en manque un, son entrée du menu le signale.

### MusicXML

L'export contient les notes, liaisons de prolongation, accords, n-olets, notes d'agrément, voix, portées de piano, tonalités, clés, chiffrages de mesure, tempo, nuances, soufflets, articulations, liaisons de phrasé, paroles, indications sur les notes, pédale forte, barres de mesure, reprises avec leurs crochets de fins (volta), noms des portées et tous les champs d'en-tête. Les mots placés sous la musique (paragraphes `\markup`) et les images n'ont pas d'équivalent en MusicXML. Relus par Euterpes, notes et signes reviennent tels qu'ils ont été écrits : une nuance ou un soufflet sur un silence fantôme (`s`, comme dans les partitions de piano entre les notes) reste sur un silence fantôme, et les notes d'agrément conservent les leurs. Les reprises reviennent en `\repeat volta` avec leurs fins `\alternative` et se jouent comme prévu. Depuis un autre programme, un signe placé là où aucune note ne commence est posé sur un silence fantôme.

Le MIDI contient les notes, le tempo, le chiffrage de mesure, la tonalité, le titre, l'instrument et le son de chaque portée (`midiInstrument`) ainsi que les paroles ; pas les liaisons de phrasé, clés, n-olets, notes d'agrément ni l'orthographe des notes.

### Contenu de chaque format

Avant d'écrire un format incapable de tout conserver, Euterpes liste, pour cette partition, les éléments qu'il perdrait : les mots sous la musique en MusicXML, les liaisons de phrasé et clés en MIDI, toute l'écriture dans un enregistrement. Appuyez sur **Exporter** pour continuer ou **Annuler**. Cochez *Ne plus me le signaler* pour supprimer cette liste ; *Options ▸ Général ▸ Indiquer ce qu'un format ne peut pas conserver avant d'y exporter* la réactive.

### Une copie de la partition dans chaque fichier

Chaque fichier exporté par Euterpes contient aussi le texte LilyPond de la partition, dans une zone de métadonnées ignorée des autres programmes : une pièce jointe `score.ly` dans un PDF (les lecteurs PDF peuvent l'extraire), un bloc de texte PNG, des commentaires JPEG, MusicXML et SVG, une piste supplémentaire MIDI, un bloc WAV, un commentaire FLAC et Ogg Vorbis, et une balise MP3. Importez un tel fichier pour récupérer exactement votre partition, commentaires compris, même après une chaîne de formats (MIDI exporté, ouvert, exporté en MP3 puis rouvert).

Sous Android, les exports PDF ne contiennent pas le texte de partition intégré. Sur aucune des
deux plateformes, cette copie intégrée ne contient d'annotations.

La copie contient une empreinte du reste du fichier. Si un autre programme modifie celui-ci, elle ne correspond plus et Euterpes lit alors le fichier de façon ordinaire ; une modification externe n'est jamais annulée. Toute personne qui reçoit le fichier reçoit aussi cette copie ; désactivez-la dans *Options ▸ Général ▸ Conserver une copie de la partition dans les fichiers exportés*, ou avec `--no-copy` en ligne de commande.

### Depuis des scripts

Les mêmes imports et exports fonctionnent sans fenêtre : voir [Ligne de commande](command-line.md).
