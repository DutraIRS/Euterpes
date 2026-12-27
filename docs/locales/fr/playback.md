# Lecture et métronome

![La barre du bas et la page du métronome](../../../website/assets/screenshots/metronome-light.png)

## Jouer une partition

Appuyez sur **Espace** sur la partition, sur **Ctrl+Espace** partout, ou sur le bouton vert Lecture. Le curseur suit la musique ; appuyez de nouveau pour mettre en pause. Vous pouvez faire défiler la vue pendant la lecture (la molette, les barres de défilement, le bouton du milieu, les flèches de page) : la vue reste où vous l'avez mise, et suit de nouveau le curseur une fois qu'il est revenu en vue ou après quatre secondes sans y toucher. **Ctrl+.** arrête et revient au début.

Pour commencer ailleurs, faites un clic droit sur la musique et choisissez *Jouer à partir d'ici*, ou, en mode Lire, cliquez sur une note et appuyez sur Lecture. La **bande au-dessus de la barre du bas** montre la pièce entière et où elle en est, avec les mesures qui se répètent ombrées : posez la souris dessus pour lire quelle mesure s'y trouve, cliquez pour aller à cette mesure, ou faites glisser pour parcourir la pièce, pendant la lecture aussi.

Le son vient d'un synthétiseur intégré, qui n'est pas un orchestre échantillonné. Pour entendre autre chose, ajoutez [votre propre soundfont](#votre-propre-soundfont).

Dans Euterpes, les positions écrites sont des fractions exactes de ronde ; elles ne deviennent des secondes qu'à la carte son, si bien que les reprises, les n-olets et les changements de tempo restent synchronisés.

La partition se joue comme un musicien la lit : les reprises et leurs fins alternatives, et le premier *D.C.* (da capo) ou *D.S.* (dal segno) écrit sur une note. À la fin de cette mesure, la musique revient au début ou au segno et continue sans ses reprises (chacune une fois, avec sa dernière fin), en s'arrêtant à la fin de la mesure marquée *Fine* pour *al Fine*, ou en sautant du premier signe de coda au second pour *al Coda*. Un *D.S.* sans segno dans la partition est joué tel qu'écrit.

La barre du bas contient :

| Commande | Ce qu'elle fait |
|---|---|
| Lecture, Arrêter | Démarrer, mettre en pause et arrêter. |
| Tempo | La vitesse en pourcentage du tempo écrit, de 25 à 400. La partition n'est pas modifiée. |
| Métronome | Démarre et arrête le métronome. Sa flèche ouvre la page Métronome et règle le décompte. Son icône, un petit pendule, oscille pendant que le métronome bat. |
| Boucle | Répéter des mesures : celles des notes sélectionnées, ou sinon les mesures choisies en faisant glisser sur la partition avec Alt (ou dans le panneau Exercice). Elles sont ombrées, et le bouton les nomme (« Mesures 5 à 8 ») ; un clic dessus met fin à la boucle. Voir [S'exercer](practice.md#loop). |
| Vitesse constante | Espacer les notes selon le temps, pour que le curseur avance à une seule vitesse sur chaque ligne de la pièce. La mesure la plus chargée de la pièce fixe la vitesse, si bien qu'une musique dense s'étale sur plus de lignes au lieu de s'entasser ; seule une mesure trop longue pour une ligne est resserrée. |
| Microphone | Garder le microphone fermé, quelle que soit la demande. |
| Son | Couper le son de tout le programme. |

Les indications qui modifient le tempo sont jouées : *rit.*, *rall.* et *ritardando* ralentissent, *accel.* et *stringendo* accélèrent, progressivement, de leur note jusqu'à *a tempo*, à la prochaine indication de tempo ou indication de ce type, à une double barre, une barre finale ou de reprise, ou à la fin. *poco* réduit le changement et *molto* l'augmente. Le métronome et l'exercice suivent ces variations.

Les notes sous une liaison de phrasé s'entendent liées : chacune déborde brièvement sur la suivante, comme dans le legato d'un musicien, et la dernière note sous la liaison s'arrête à temps.

**Lecture ▸ Solo** fait entendre une seule portée, par exemple une main d'une pièce pour piano ; **Toutes les parties** rétablit les autres, tout comme l'ouverture d'une autre pièce. Le son exporté contient toujours toutes les portées.

Une syntaxe de partition, des articulations ou des nuances non prises en charge peuvent ne pas sonner comme vous l'attendez. Le texte fait toujours foi.

## Le métronome

Il y a un seul métronome, avec un seul interrupteur : le bouton **Métronome** de la barre du bas, et **Démarrer** et **Arrêter** sur la page **Métronome** (**Ctrl+4**, ou la flèche du bouton), sont le même interrupteur. Éteignez-le à un endroit et il est éteint partout. Il est éteint à chaque démarrage d'Euterpes.

Tant qu'il est allumé, il bat avec la partition quand elle joue, à chaque temps avec l'accent sur le premier de chaque mesure, en suivant le chiffrage de mesure, les levées et les changements de tempo de la partition. Quand la partition arrive à sa fin, il continue seul au tempo de la page Métronome. **Arrêter** arrête la partition et le métronome ensemble, tout comme la fin d'une séance d'exercice.

**La page Métronome** a un grand pendule oscillant, le tempo avec son nom italien, **−** (plus lent) et **+** (plus rapide), les temps par mesure et **Tapoter** (tapotez le tempo voulu, et le métronome le suit). Vous pouvez aussi saisir la tige : la hauteur à laquelle vous la faites glisser règle le tempo (plus haut, c'est plus lent, comme avec le poids d'un métronome mécanique), et la lâcher démarre le métronome à ce tempo, en oscillant à partir du côté où vous l'avez lâchée. Un clic sur la tige qui oscille l'arrête. Les tempos vont de 30 à 250 par minute. **Affichage** montre le temps autrement que par le pendule : une **barre de temps** (une marque par temps, qui se remplit au fil de la mesure), une **balle oscillante** (elle atteint un bout à chaque clic), un **cercle** (une part qui grandit jusqu'au cercle complet sur la mesure, un trait par temps) ou un **polygone** (une figure qui a un côté par temps : une balle longe un côté à chaque temps et heurte le suivant au clic, qui s'allume ; la mesure finie, elle est revenue à son point de départ). Le premier temps d'une mesure s'allume dans la couleur d'accentuation. La page se souvient de l'affichage.

**Décompte avant le début de la partition** (sur la page, ou *Décompte avant la lecture* dans la flèche du bouton de la barre du bas) règle combien de mesures, jusqu'à quatre, le métronome bat après que vous avez appuyé sur Lecture et avant que la musique ne commence au début. Il est *Désactivé* par défaut : la musique commence tout de suite.

Tant que le métronome bat, sur n'importe quelle page, le petit pendule de son bouton oscille dans la barre du bas. Désactivez ce petit pendule dans les Options.

Le métronome peut aussi osciller **derrière la partition**, grand et pâle, pour voir la pulsation sans quitter les notes des yeux. Cochez *L'afficher derrière la partition* dans la flèche du bouton de la barre du bas et réglez-y sa **taille** : il se montre tant que le menu est ouvert, vous voyez donc la taille en la choisissant. Ensuite, il apparaît chaque fois que le métronome bat, dans la vue choisie sur la page Métronome. Les deux choix sont aussi dans les Options.

## Votre propre soundfont

*Options ▸ Son* vous permet d'ajouter un fichier SoundFont 2 (`.sf2`).

1. Choisissez **Ajouter une soundfont…** et sélectionnez le fichier.
2. Choisissez sous **Son de la musique** quel instrument joue, et sous **Son de la note de l'accordeur** lequel la fait entendre (ou laissez-les sur *Synthétiseur intégré* et *Note d'accordage simple*).
3. **Conserver une copie dans le dossier du programme** copie le fichier dans le dossier de données d'Euterpes. Sinon, le fichier reste où il est et il est lu à cet endroit.
4. Sous **Vos soundfonts**, **Utiliser** à côté de *Synthétiseur intégré* revient à celui-ci, et **Utiliser** à côté d'un fichier ajouté auparavant reprend ce fichier. **Supprimer** (pour une copie) ou **Retirer de la liste** enlève un fichier de la liste ; votre fichier d'origine n'est pas touché.

Une portée qui nomme son propre son (le `midiInstrument` de LilyPond, qu'écrit l'[attribution d'un instrument à une portée](composition.md)) joue ce son General MIDI de votre soundfont ; toutes les autres portées, et une portée dont le son manque au fichier, jouent l'instrument que vous avez choisi. Le synthétiseur intégré a un seul son pour tout.

Les fichiers WAV, FLAC, MP3 et Ogg Vorbis exportés utilisent le son choisi. Sans soundfont, tout fonctionne avec le synthétiseur intégré. Un fichier inutilisable est refusé, avec la raison.

## Exporter le son

*Exporter en WAV*, *Exporter en FLAC*, *Exporter en MP3* et *Exporter en Ogg Vorbis* rendent l'interprétation en arrière-plan, la barre inférieure montrant leur avancement, et n'écrivent le fichier qu'à l'endroit choisi. Voir [Import et export](import-export.md#audio).
