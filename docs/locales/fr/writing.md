# Écrire de la musique

Dans Euterpes, une partition est un fichier texte LilyPond `.ly`. Sur la page **Écrire**, elle se modifie de deux manières côte à côte : dans le texte et sur la portée. Les deux changent le même texte.

![La page Écrire](../../../website/assets/screenshots/write-light.png)

## Le texte fait foi

Euterpes ne conserve pas une autre copie réécrite dans le fichier. Cliquer ou faire glisser sur la portée produit une petite modification du texte, comme une saisie. Le reste du fichier demeure identique : commentaires, espacement et commandes inconnues.

**Ctrl+Z** annule donc une action sur la portée comme une frappe. **Annuler** et **Rétablir** suivent les onglets du ruban, près de Nouveau, Ouvrir et Enregistrer, quel que soit l'onglet actif.

## Écrire dans le texte

Saisissez du LilyPond. Partition minimale :

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Après une courte pause, la portée suit. La barre inférieure joue la musique visible.

**Problèmes.** Le texte illisible est souligné ; survolez-le pour l'explication. Le signe de la barre inférieure compte les problèmes et mène au suivant. Un problème n'empêche ni l'affichage ni la lecture du reste. Ce que le lecteur conserve sans le dessiner n'est pas une erreur. Voir [Texte de la partition](score-text.md).

**Texte et portée.** Cliquez sur une note pour sélectionner son texte ; déplacez le curseur texte pour mettre sa note en évidence.

**Masquer le texte.** Le premier bouton de la barre d'outils, **Ctrl+T**, ou le ruban du séparateur fait glisser le texte et le rappelle à sa largeur précédente. *Affichage ▸ Afficher le texte* fait de même. La taille se règle dans Options.

## Écrire sur la portée

### Lire et Modifier

Une pièce s'ouvre en **Lire** : aucun clic, glisser ou touche sur la portée ne la change. Cliquer sur une note y place le début de lecture. **E** ou le crayon près d'Annuler passe en **Modifier**, où les clics sélectionnent et la palette, le clavier ou le glisser modifient la partition ; **E** revient en Lire. En Lire, une tentative affiche « Appuyez sur E pour modifier la partition ». Activer un signe, une altération, une durée, Déplacer ou un mode Mesure passe automatiquement en Modifier.

### Sélection

- Cliquez sur une note ou un silence ; cliquer sur une note la fait aussi entendre.
- Tracez un rectangle pour sélectionner tout ce qu'il touche.
- **Maj** ou **Ctrl** + clic ajoute ou retire une note.
- **Ctrl+A** sélectionne toutes notes et silences (*Édition ▸ Sélectionner toutes les notes*).
- Un clic sur la portée vide, sans valeur choisie, désélectionne.

En **Lire**, cliquer sur une note ou la portée pendant l'arrêt ou la pause y place le curseur de lecture. En **Modifier**, le clic sélectionne. Le pointeur annonce l'action : croix pour écrire, flèche ailleurs. Le curseur texte ne concerne jamais la portée.

### Déplacement

- Saisissez une note et déplacez-la verticalement pour changer sa hauteur. Avec plusieurs notes sélectionnées, l'une entraîne le groupe.
- **Haut** / **Bas** déplace d'un degré ; **Ctrl+Haut** / **Ctrl+Bas** d'une octave.
- Faites-la glisser **latéralement** vers un autre temps de sa voix : elle remplace la note ou le silence de même durée, l'ancien emplacement devient un silence et la mesure reste complète. Un glisser doit être surtout horizontal ; verticalement, il change la hauteur.

### La palette

La palette se trouve dans les onglets du ruban :

- **Écrire** : mode souris, valeurs de notes, silences, altérations, presse-papiers et paroles.
- **Signes** : articulations, ornements, nuances, signes, expression, tempo, répétitions et pédales.
- **Partition** : clé, tonalité, mesure, barres et titres.
- **Instruments** : portées, étendues, parties et transposition.
- **Affichage** : zoom, présentation, pages et texte.

Nouveau, Ouvrir, Enregistrer, Annuler et Rétablir suivent les onglets ; Importer, Enregistrer en notation et Exporter sont à droite sur tous les onglets.

Cliquez sur un symbole pour l'activer, puis sur les notes cibles, ou déposez-le. Une seconde application retire le même signe, mot, émoji ou lettre de repère. Une altération ne touche que la note d'accord cliquée. **Paroles** et **Accord** fonctionnent pareil : bouton, note, puis saisie. Une clé, une tonalité ou un chiffrage peut être déposé dans une mesure.

| Groupe | Symboles |
|---|---|
| Valeurs | ronde, blanche, noire, croche, double, triple et quadruple croche selon le menu ; touches 1 à 6 |
| Points et liaisons | point (.), liaison vers la note suivante |
| Silences | silence de même durée (Suppr), ou silences choisis |
| Altérations | dièse (+), bémol (-), bécarre (=), double dièse, double bémol, forcée (!) ou de précaution (?) |
| Articulations | staccato, staccatissimo, accent, tenuto, marcato, portato, points d'orgue |
| Ornements | trille, mordant, trille renversé, turn, arpège ; les ornements sont joués |
| Cordes et vents | coups d'archet, harmonique, pizzicato claqué, son étouffé, corde à vide |
| Octave | 8va / 8vb : première puis dernière note ; réappliquer retire le signe |
| Nuances | de ppp à fff, sfz, fp, crescendo et decrescendo ; avec plusieurs notes, un soufflet les couvre |
| Expression | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato* ou mots libres ; le bouton **☺** ouvre symboles et émojis |
| Tempo | mot, valeur métronomique ou les deux ; *rit.*, *accel.*, *a tempo* |
| Répétitions | mesures, deux fins, segno, coda, *D.C. al Fine*, *D.S. al Coda*, *Fine* |
| Pédales | forte, relâchement, changement, sostenuto, una corda et tre corde ; chaque pédale est indépendante |
| Triolets et ornements | triolet de même durée, appoggiature |
| Doigtés | nombres 0 à 5, repris en MusicXML |
| Glissando | ligne jouée par demi-tons jusqu'à la note suivante |
| Trémolo | répétition en croches, doubles ou quadruples croches |
| Césure et respiration | silence d'un temps, ou courte respiration |
| Barres | doubles et finales en fin de mesure |
| Clés | sol, ténor, fa, ut troisième ligne |
| Mesures | 2/4, 3/4, 4/4, 6/8 |

Choisir une valeur modifie la sélection et devient celle des nouvelles notes.

### Nouvelles notes

- Avec une valeur choisie, cliquez dans un espace vide pour écrire dans un silence ou après la dernière note.
- Appuyez sur **A** à **G** pour ajouter cette note après la sélection.
- Déposez une valeur depuis la palette.

### Plusieurs notes

| Pour | Action |
|---|---|
| Copier, couper, coller | **Ctrl+C**, **Ctrl+X**, **Ctrl+V** ; collage après la note sélectionnée |
| Dupliquer | **Ctrl+D** |
| Supprimer | **Suppr** ou **Retour arrière** transforme les notes en silences |
| Transposer | *Édition ▸ Transposer…* (**Ctrl+Maj+T**), par intervalle ou tonalité |
| Titres | *Partition ▸ Titres*, ou double-clic : dédicace, titre, sous-titre, compositeur et catalogue dans `\header` |

Chaque opération est une seule étape d'annulation.

## Mesures entières

Activez un outil **Mesure** (*Écrire ▸ Mesures*) : **Toutes les portées** ou **Cette portée**. Un **⊕** au-dessus des barres ajoute une mesure vide. Faites glisser une mesure sur une autre pour la déplacer. Cliquez pour la sélectionner ; **Maj** + clic étend la sélection. Puis utilisez *Actions sur la mesure* :

| Pour | Action |
|---|---|
| Insérer une mesure vide | **Inser** |
| Ajouter une mesure vide à la fin | menu Actions sur la mesure |
| Dupliquer | **Ctrl+D** |
| Supprimer | **Suppr** |
| Vider avec des silences | menu Actions sur la mesure |
| Déplacer avant ou après | **Alt+Gauche**, **Alt+Droite** |

Sur une seule portée, les ajouts, duplications et suppressions déplacent la musique suivante et comblent les manques par des silences. Les signes entre mesures restent à leur place. Toute modification est vérifiée : si une barre ne correspond pas exactement à son contenu, rien ne change et la barre inférieure l'explique. Les structures inhabituelles, comme les voix traversant les barres ou `\parallelMusic`, se corrigent dans le texte.

## Tonalités, mesures et clés

Déposez une clé ou un chiffrage depuis la palette sur une note pour écrire `\clef` ou `\time`. Pour une tonalité, choisissez **Tonalité** et cliquez sur une note ; `\key d \major` est écrit au début de la mesure. Tonalités et mesures touchent toutes les portées ; une portée transpositrice reçoit la tonalité lue ; une clé ne touche que sa portée. L'onglet Instruments permet d'ajouter une portée ([Composition](composition.md)).

## Jouer pendant l'écriture

Lecture (**Ctrl+Espace**) reste disponible. Les portées sans note dans un système sont omises, comme dans le prélude de Rachmaninov, mais les clics trouvent toujours la bonne portée.

## Pages

La partition peut afficher une page à la fois (**Affichage ▸ Afficher une page à la fois**, Ctrl+Maj+P), tournée avec **Ctrl+Gauche** / **Ctrl+Droite**, ou suivre le curseur sur une ligne. Le papier — A3, A4, A5, Letter, Legal, Tabloid ou dimensions personnalisées, portrait ou paysage — et les espaces se règlent dans Options. Les pages se coupent aux barres. Le défaut est A4 avec 2 cm de marge ; *Ajuster à la fenêtre* remplace ces dimensions par celles de la fenêtre.

La page écran préfigure l'impression : *Exporter en PDF* utilise la même disposition.

## Gravure pour impression

Le graveur intégré est rapide. Si [LilyPond](https://lilypond.org/) est installé, *Exporter* propose aussi PDF, PNG, SVG et aperçu gravés par lui. S'il n'est pas trouvé, indiquez son emplacement dans Options. Les erreurs LilyPond affichent un bouton **Aller à la ligne**. Voir [Gravure LilyPond](lilypond.md).

## Sécurité

Un fichier LilyPond peut contenir un programme Scheme. Le lecteur d'Euterpes ne l'exécute pas, mais LilyPond oui lors de la gravure. Ne gravez une partition provenant d'une source non fiable qu'après l'avoir lue.
