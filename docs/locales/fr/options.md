# Options

**Options** (l'engrenage au bas de la barre latérale, *Aide ▸ Options…* ou **Ctrl+,**) rassemble toutes les préférences d'Euterpes. Comme dans les fenêtres de réglages de Windows, un changement attend que vous appuyiez sur **Appliquer** (grisé tant que rien n'a changé) ou sur **OK**, qui applique et ferme ; **Annuler**, Échap ou le bouton de fermeture de la fenêtre oublient ce qui n'a pas été appliqué. Ainsi, faire varier un nombre, comme la taille de la partition imprimée, ne remet en page une grande partition qu'une seule fois. Les boutons qui agissent sur des fichiers sur-le-champ, comme ajouter, télécharger ou supprimer une soundfont ou choisir le dossier de la bibliothèque, prennent toujours effet immédiatement. Les choix présents ailleurs, comme les réglages d'exercice du panneau d'exercice ou le mode de page de l'onglet Affichage, sont le même réglage : modifiez-le à un endroit et l'autre suit.

## Général

- **Langue** de l'interface. Elle est utilisée à partir du prochain démarrage.
- **Noms des notes** : **Lettres** (C D E F G A B), **Lettres allemandes** (C D E F G A H, B désignant B♭) ou **Solfège** (Do Ré Mi Fa Sol La Si, Do étant toujours C). Cela change les noms que le programme affiche, comme la note que vous faites glisser, les touches de la fenêtre Transposer, l'accordeur (son La4 compris) et les listes de notes hors étendue. Le texte de la partition garde les noms de notes de LilyPond.
- **Bibliothèque** : l'endroit où vos pièces sont conservées. **Modifier…** la déplace vers un autre dossier (voir [La bibliothèque](library.md)).
- **Ouvrir le morceau qui était ouvert la dernière fois**, désactivé au départ ; sinon le programme s'ouvre sur l'*Épitaphe de Seikilos*.
- **Rechercher des mises à jour au démarrage** : la seule requête qu'Euterpes fait de lui-même (voir [Confidentialité](privacy.md)).
- **Conserver une copie de la partition dans les fichiers exportés**, activé au départ : un fichier PDF, image, MIDI, MusicXML ou audio se rouvre alors ici sans rien perdre ([Import et export](import-export.md#une-copie-de-la-partition-dans-chaque-fichier)). Toute personne à qui vous envoyez le fichier reçoit aussi la copie.
- **Indiquer ce qu'un format ne peut pas conserver avant d'y exporter**, activé au départ ([Contenu de chaque format](import-export.md#contenu-de-chaque-format)).
- **Programme LaTeX (facultatif)** : le programme qui compose les blocs de texte LaTeX (pdflatex, xelatex ou tectonic), quand Euterpes ne le trouve pas tout seul.

## Apparence

- **Thème** du programme : suivre Windows (sous Linux, suivre le système), clair, sombre, sépia, minuit, noir ou contraste élevé. **Noir** est le thème sombre sur un noir pur : sur un écran OLED, les pixels noirs sont éteints, ce qui économise l'énergie et donne le rendu le plus profond dans une pièce sombre.
- **Couleur d'accentuation**, **Couleur du texte**, **Couleur des liens** et **Couleur de sélection** : vos propres couleurs par-dessus le thème choisi. La couleur des liens sert aux liens, comme ceux des cartes du tutoriel ; la couleur de sélection sert au texte sélectionné et aux notes sélectionnées sur la partition. Si vous ne les choisissez pas, les liens et la sélection prennent la couleur d'accentuation. Cliquez sur la pastille pour choisir une couleur ; le programme l'adopte à l'application et la garde, même quand vous changez de thème. **Utiliser la couleur du thème** rétablit celle du thème. Le texte sur l'accentuation, et sur la sélection, devient noir ou blanc, selon ce qui se lit le mieux.
- **Thème de la partition** : les couleurs du papier et de l'encre de la partition, indépendamment du thème du programme.
- **Taille du texte de l'éditeur**, et si les longues lignes **sont coupées au bord de la fenêtre**.

## Accessibilité

- **Taille du programme**, de 100 % à 200 % par pas de 10 % : tout le programme, ses fenêtres et ses textes, dessiné plus grand ou plus petit. Elle est utilisée au prochain démarrage, comme la langue, et le programme propose de redémarrer quand vous en choisissez une. Une taille définie avec `QT_SCALE_FACTOR` dans l'environnement l'emporte sur ce choix ; le programme ne demande donc rien tant qu'une taille est définie.
- **Mouvement calme**, un seul interrupteur qui arrête tout mouvement que le programme fait de lui-même : la note au curseur cesse de battre, l'accord qu'attend la musique pendant l'exercice garde sa taille au lieu de respirer, les notes que vous jouez ne tremblent ni n'éclatent (ni halo, ni aura, ni étincelles, étoiles, cœurs ou feu d'artifice), un curseur rebondissant reste fixe sous forme de point ou d'émoji, et le contour du projecteur du tutoriel ne bouge plus au lieu de pulser. Rien de ce que fait la musique elle-même n'est touché : le curseur suit toujours la musique, et le pendule du métronome a son propre interrupteur.
- **Couleurs du verdict** : comment l'exercice indique le sort d'une note, sur la partition et dans les compteurs du panneau. Les couleurs propres au thème disent vert pour à temps, ambre pour en avance ou en retard, rouge pour fausse et violet pour manquée. L'autre jeu, pour les yeux qui ne distinguent pas le rouge du vert, dit **bleu** pour à temps, **jaune ou ocre** pour en avance ou en retard et **orange** pour fausse — un jeu pour les thèmes clairs et un pour les sombres. Une note manquée garde sa couleur dans les deux.
- **Sous la souris : nommer la note sur laquelle la souris s'arrête**, activé au départ : en mode Modifier, une petite étiquette donne le nom de la note, sa mesure et son temps.

Les thèmes se trouvent sur la page Apparence, et les couleurs des notes, pour les lire, sur la page Vue partition. Le contrôle sur lequel agit le clavier est toujours visible : boutons, cases à cocher, lignes de liste et onglets portent un anneau quand ils ont le focus, et les champs de texte gardent leur soulignement.

## Vue partition

- **Papier**, en paysage ou non, ou une taille **personnalisée** ; les **marges de la page** ; l'**espace entre les lignes de musique**, **entre les portées**, **entre le titre et le sous-titre** et **au-dessus du compositeur**. La vue en pages et l'export PDF les respectent. Quand le fichier fixe son propre espacement entre les lignes ou les portées, ou sa propre feuille et ses marges dans `\paper`, ce sont les siens qui servent, à l'écran comme dans le PDF.
- **Taille de la partition imprimée** change la taille réelle de la musique sur le papier et dans le PDF, indépendamment du zoom de l'écran. 100 % correspond à la taille que le fichier fixe avec `set-global-staff-size`, sinon à la taille automatique ; un pourcentage plus grand peut demander plus de pages. Un système trop haut pour la feuille choisie est réduit pour tenir.
- **Numéros de page, en-tête et pied de page** : position du numéro (en haut à droite, en haut ou en bas au centre, en bas à droite, ou aucun), numéro de la première page et présence ou non d'un numéro sur celle-ci, un **en-tête** pour les pages après la première et un **pied de page** pour toutes. Dans l'en-tête et le pied de page, `{title}`, `{composer}` et `{page}` remplacent le titre, le compositeur et le numéro de la page. Ce que le fichier fixe lui-même l'emporte : `first-page-number` et `print-first-page-number`, la place que le markup de son en-tête ou de son pied de page donne au numéro (aucun, s'il redéfinit les en-têtes sans lui), et les lignes de son `oddFooterMarkup`, qui remplacent le pied de page saisi ici.
- Les noms des instruments suivent le fichier, comme LilyPond les imprime : le `instrumentName` d'une portée se place avant la première ligne, son `shortInstrumentName` (de son bloc `\with` ou d'un `\set Staff.shortInstrumentName` initial) avant les suivantes, et rien quand elle n'en a pas. La première ligne commence à l'`indent` du bloc `\paper` du fichier depuis la marge, les autres à `short-indent`, quand le fichier les fixe ; sinon chaque ligne est en retrait de ce que demandent ses propres noms. **Répéter le nom complet des instruments quand il n'y a pas de nom court**, désactivé au départ, place le nom complet avant chaque ligne d'une portée sans nom court.
- **Afficher la partition** en un long défilement, en pages une à une, ou en une ligne dont la musique défile devant le curseur.
- **Espacer les notes selon le temps**, afin que le curseur avance à vitesse constante.
- **Colorer les notes pour les lire** : *Colorer les dièses et les bémols* peint chaque note altérée (sa tête, son signe, sa hampe, son crochet, ses points et son propre segment de ligature) dans la couleur des dièses ou des bémols ; *Colorer chaque note selon son nom* peint chaque Do, Ré, etc. dans une couleur à lui. Une note d'un accord ne garde sa couleur que sur sa propre tête, sauf si toutes les notes de l'accord la partagent. Chaque couleur se change avec une pastille.

## Exercice

- **Mode d'exercice** : *Attendez-moi* (la partition attend chaque note juste) ou *Garder le tempo*.
- **Jouer avec** : les touches à l'écran et celles de l'ordinateur, le microphone, ou un clavier MIDI choisi dans le panneau d'exercice.
- **Faire jouer aussi ma partie**, **faire entendre les notes que je joue**, **accepter la bonne note dans n'importe quelle octave**, **enregistrer chaque séance d'exercice pour la revoir**.
- Ce que la partition montre pendant que vous jouez : les notes jouées en **ombre**, la note au curseur qui **bat**, **la durée pendant laquelle chaque note a été tenue**.
- **Une boucle commence plus lentement, puis accélère** : où commence une boucle lente et de combien chaque passage est plus rapide. Les mesures de la boucle appartiennent à la pièce et se choisissent dans le panneau d'exercice.
- **Synchronisation** : le **délai d'entrée** et le **pendule** qui oscille avec les clics, et le **métronome derrière la partition** avec sa taille.
- **La note que vous avez jouée** : sa tête **bat** ; ou **toute la note grandit et tremble**, puis revient à la normale.
- **Éclats à chaque note réussie** : un anneau de halo en expansion, une aura lumineuse, des étincelles volantes, des étoiles scintillantes, des cœurs flottants. Le **feu d'artifice** a son propre groupe.
- **Couleurs des effets** : le halo et l'aura prennent toujours la couleur du résultat de la note ; les étincelles, étoiles, cœurs et feux d'artifice prennent la **palette** choisie : arc-en-ciel (toutes les couleurs, passant d'une note à l'autre), chaude, froide, pastel, or, ou **mes trois couleurs personnelles**, choisies avec des pastilles.
- **Le curseur** : son style (une barre, un point, un point rebondissant, un émoji ou un émoji rebondissant), son émoji et sa taille.

## Son

- **Couper le son de tout le programme**, et **garder le microphone fermé**, quelle que soit la demande. Les deux boutons à droite de la barre du bas font de même.
- **Microphone** : celui qui écoute, ou *Comme le système*. Un microphone branché plus tard apparaît dans la liste après le redémarrage du programme.
- **Décompte avant la lecture**, en mesures : 0 démarre la musique tout de suite.
- **Hauteur du La4 pour l'accordeur**, de 400 à 480 Hz.
- **Retarder le curseur pour qu'il corresponde au son** : combien de temps le curseur, les pendules et les autres affichages du
  temps attendent que le son soit entendu. Une carte son joue le son un peu après l'avoir reçu ;
  sans ce réglage, le curseur passe donc sur une note, ou le pendule atteint son côté, juste avant
  que vous l'entendiez. **Automatique** attend aussi longtemps que l'indique la carte son ; si le son
  semble encore en retard, augmentez la valeur (jusqu'à 500 ms) pendant que la musique ou le métronome joue, jusqu'à les aligner.
  Cela ne change rien au moment où les notes sonnent ni à l'évaluation de votre jeu à l'exercice.
- **Soundfonts** pour la musique et pour la note de l'accordeur (voir [Vos propres soundfonts](soundfonts.md)), et emplacement de LilyPond (voir [Gravure avec LilyPond](lilypond.md)).

## Conservés là où vous les utilisez

Certains choix sont mémorisés par la page qui les utilise et ne sont pas répétés dans les Options : la taille et la position de la fenêtre, les fichiers récents, le zoom, le texte à côté de la partition et sa largeur, le ruban replié, les choix de Réglages dans l'onglet Exercice affichés ou repliés, les mesures d'une boucle, les choix de chaque exercice de la page Exercice, le tempo et les temps de la page Métronome, l'instrument, la note et la comparaison de la page Accordeur, et la progression de l'aventure.
