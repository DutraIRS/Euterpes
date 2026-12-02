# Options

**Options** (l'engrenage au bas de la barre latérale, *Aide ▸ Options…* ou **Ctrl+,**) rassemble toutes les préférences d'Euterpes. Chaque changement s'applique immédiatement et est conservé ; **Fermer** ferme seulement la fenêtre. Les choix présents ailleurs, comme les réglages d'exercice ou le mode de page de l'onglet Affichage, sont les mêmes : les modifier à un endroit met l'autre à jour.

## Général

- **Thème** du programme : suivre Windows, clair, sombre, sépia, minuit, noir ou contraste élevé. **Noir** utilise un noir pur : les pixels d'un écran OLED sont alors éteints.
- **Couleur d'accentuation**, **Couleur du texte**, **Couleur des liens** et **Couleur de sélection** : vos couleurs, indépendamment du thème. La couleur de lien concerne notamment les cartes du tutoriel ; celle de sélection concerne le texte et les notes sélectionnés. Faute de choix, elles utilisent la couleur d'accentuation. Cliquez sur la pastille, le programme change immédiatement et mémorise le choix, y compris entre thèmes. **Utiliser la couleur du thème** rétablit celle-ci. Le texte sur une accentuation ou une sélection devient noir ou blanc selon sa lisibilité.
- **Langue** de l'interface, utilisée au prochain démarrage.
- **Noms des notes** : **Lettres** (C D E F G A B) ou **Solfège** (Do Ré Mi Fa Sol La Si, Do représentant toujours C). Cela modifie immédiatement les noms affichés pour les notes déplacées, les touches de transposition, l'accordeur et les listes hors étendue. Le texte LilyPond conserve ses noms.
- **Bibliothèque** : emplacement des pièces. **Modifier…** la déplace vers un autre dossier (voir [La bibliothèque](library.md)).
- **Taille du texte de l'éditeur** et coupe des longues lignes **au bord de la fenêtre**.
- **Rechercher des mises à jour au démarrage** : la seule utilisation réseau d'Euterpes (voir [Confidentialité](privacy.md)).
- **Conserver une copie de la partition dans les fichiers exportés**, activé au départ : PDF, images, MIDI, MusicXML et audio peuvent être rouverts sans perte ([Import et export](import-export.md#une-copie-de-la-partition-dans-chaque-fichier)).
- **Indiquer ce qu'un format ne peut pas conserver avant l'export**, activé au départ ([Contenu des formats](import-export.md#contenu-de-chaque-format)).

## Vue de la partition

- **Thème de la partition** : couleurs du papier et de l'encre, séparées de celles du programme.
- **Papier**, portrait ou paysage ou taille personnalisée ; **marges** ; **espace entre les systèmes**, **entre les portées**, **entre titre et sous-titre** et **au-dessus du compositeur**. La vue de page et l'export PDF les respectent.
- **Taille de la partition imprimée** change la taille réelle de la musique sur le papier et dans le PDF, indépendamment du zoom de l'écran. 100 % correspond à la taille automatique ; un pourcentage plus grand peut demander plus de pages. Un système trop haut pour la feuille choisie est réduit pour tenir.
- **Numéros de page, en-tête et pied de page** : position du numéro (en haut à droite, en haut ou en bas au centre, en bas à droite, ou aucun), numéro de la première page et présence ou non d'un numéro sur celle-ci, un **en-tête** pour les pages après la première et un **pied de page** pour toutes. Dans l'en-tête et le pied de page, `{title}`, `{composer}` et `{page}` remplacent le titre, le compositeur et le numéro de la page.
- **Abréger les noms des instruments après la première page**, désactivé au départ : utilise le `shortInstrumentName` entre guillemets du bloc `\with` d'une portée ou un `\set Staff.shortInstrumentName` initial sur les pages suivantes, dans la vue en pages et dans le PDF. Tous les systèmes de la première page gardent le `instrumentName` complet, de même qu'une portée sans nom court.
- Affichage en **long défilement**, **pages séparées** ou **une ligne** dont la musique passe devant le curseur.
- **Espacer les notes selon le temps**, pour une vitesse constante du curseur.
- **Colorer les notes** : *Colorer les dièses et bémols* colore chaque note altérée avec la couleur correspondante ; *Colorer chaque note selon son nom* donne une couleur propre à chaque Do, Ré, etc. Dans un accord, chaque tête garde sa couleur sauf si toutes sont identiques. Chaque couleur se règle par une pastille.

## Exercice

- **Mode d'exercice** : *Attendez-moi* ou *Garder le tempo*.
- **Jouer avec** : touches à l'écran et du clavier, microphone ou clavier MIDI.
- **Faire entendre ma partie aussi**, **jouer les notes saisies**, **accepter la bonne note dans toute octave**.
- Affichage pendant le jeu : ombres, note au curseur pulsante et durées tenues.
- **Boucle lente puis accélération** : point de départ et gain à chaque passage.
- **Synchronisation** : délai d'entrée et pendule.
- **Note touchée** : tête pulsante ou toute la note grandissant et tremblant.
- **Effets** depuis chaque note réussie : halo, aura, étincelles, étoiles, cœurs ou feux d'artifice, avec leurs palettes.
- **Curseur** : style (barre, point, point rebondissant, émoji ou émoji rebondissant), émoji et taille.

## Son

- Couper tout le programme ou garder le microphone fermé. Les boutons à droite de la barre inférieure font de même.
- **Décompte avant la lecture**, en mesures ; 0 démarre immédiatement.
- **Hauteur du La4** pour l'accordeur, de 400 à 480 Hz.
- **Retard de l'image** : temps d'attente du curseur, des pendules et vues de rythme. Le mode automatique utilise la latence annoncée par la carte son ; augmentez-la jusqu'à 500 ms si le son semble encore tardif. Cela ne change ni le son des notes ni leur évaluation.
- **Soundfonts** et emplacement de LilyPond ([Vos soundfonts](soundfonts.md), [Gravure LilyPond](lilypond.md)).

## Conservé avec chaque page

Certains choix sont mémorisés par leur page plutôt que répétés dans Options : taille et position de fenêtre, fichiers récents, zoom, panneau de texte et largeur, ruban replié, mesures de boucle, tempo et battements du Métronome, instrument, note et comparaison de l'Accordeur, et progression de l'aventure.
