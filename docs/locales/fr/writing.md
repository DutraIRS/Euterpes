# Écrire de la musique

Dans Euterpes, une partition est un fichier texte LilyPond `.ly`. Sur la page **Écrire**, vous l'écrivez de deux manières, côte à côte : dans le texte et sur la portée. Les deux changent le même texte : vous pouvez donc passer de l'une à l'autre quand vous voulez.

![La page Écrire](../../../website/assets/screenshots/write-light.png)

## Le texte fait foi

Euterpes ne garde jamais une copie séparée de la musique qu'il réécrirait dans le fichier. Quand vous cliquez ou faites glisser sur la portée, le programme calcule une petite modification du texte et l'applique, comme si vous l'aviez tapée. Tout le reste du fichier reste exactement tel que vous l'avez écrit : commentaires, espacement, commandes qu'Euterpes ne connaît pas. Les annotations à main levée et de texte font exception : elles sont conservées dans un fichier annexe séparé.

Cela signifie aussi que **Ctrl+Z** annule une modification sur la portée comme n'importe quelle saisie, une étape par action. Les flèches **Annuler** et **Rétablir** se trouvent tout à gauche du ruban, avant ses onglets, à côté de Nouveau, Ouvrir et Sauvegarder : elles sont donc là quel que soit l'onglet ouvert ; elles sont grisées tant qu'il n'y a rien à annuler ou à rétablir. Posez la souris sur l'une d'elles pour lire quelle étape elle prend ; la barre du bas dit ce qui a été annulé ou rétabli. Ce que vous tapez juste après une modification sur la portée est une étape à part.

## Une nouvelle partition

*Fichier ▸ Nouveau* (**Ctrl+N**) propose une partition vide, ou une partition **comme celle qui est ouverte** : les mêmes portées, instruments, clés, armure et mesure, avec autant de mesures que vous en demandez et un silence dans chacune.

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

Arrêtez de taper un instant et la portée suit. La barre du bas joue la musique que vous voyez.

**Problèmes.** Ce qu'Euterpes ne peut pas lire est souligné dans le texte. Posez la souris sur le soulignement pour en lire la raison. Un signe dans la barre du bas compte les problèmes ; cliquez dessus pour aller au suivant, ou maintenez **Maj** et cliquez pour aller au précédent. Une fenêtre dit ce qui ne va pas à cet endroit et offre aussi *Problème précédent* et *Problème suivant*. Un problème n'empêche pas le reste de la partition de s'afficher et de se jouer. Ce que le lecteur conserve sans le dessiner n'est pas un problème. [Texte de partition](score-text.md) liste ce qui est compris.

**Texte et portée ensemble.** Cliquez sur une note de la portée et son texte est sélectionné. Déplacez le curseur du texte et sa note est mise en évidence. Ce qu'une modification sur la portée a changé dans le texte reste teinté jusqu'à ce que vous fassiez autre chose.

**Trouver des mots et des mesures.** **Ctrl+F** ouvre sous le texte une barre qui y recherche des mots, et la partition montre chaque endroit ; **F3** va au suivant et **Maj+F3** au précédent. **Ctrl+H** les remplace aussi, un seul ou tous ; tous ensemble ne font qu'une étape pour Annuler. **Ctrl+G** demande le numéro d'une mesure et y va, dans le texte et sur la partition. Les trois sont dans le menu *Édition*.

**Masquer le texte.** **Ctrl+T**, la languette du séparateur à côté du texte, ou **Texte** dans l'onglet Affichage fait glisser le texte vers la gauche et le ramène, à la largeur où vous l'avez laissé. *Affichage ▸ Afficher le texte* fait de même. Faites glisser le séparateur pour élargir ou rétrécir le texte. La taille du texte se règle dans *Options ▸ Apparence ▸ Taille du texte de l'éditeur*.

## Écrire sur la portée

### Lire et Modifier

Une pièce s'ouvre en mode **Lire** : rien de ce que vous faites sur la portée ne la change, ni un clic, ni un glissement, ni une
touche. Un clic sur une note déplace le point où Lecture commence, pour que vous puissiez écouter à partir de là. Appuyez sur **E**, ou sur
*Modifier* dans le groupe **Souris**, à gauche du ruban, pour passer en mode **Modifier**, où les clics sélectionnent et où la palette, les touches et
les glissements modifient la partition, et de nouveau sur **E** (ou sur *Affichage*) pour revenir à Lire. Ce groupe
y reste dans tous les onglets. En mode Modifier, un clic ne déplace jamais le curseur de lecture :
il ne gêne donc jamais. En mode Lire, une modification tentée affiche « Appuyez sur E pour modifier la partition » dans une
petite étiquette à l'endroit du clic et dans la barre du bas ; cliquer sur un outil qui s'active (un signe, une altération, une
durée, Déplacer ou un mode Mesure) passe en mode Modifier et l'y active à la place.

La barre du bas dit toujours ce que fait maintenant un clic sur la partition : Lire ou Modifier, l'outil en main, ou
la note qu'une liaison d'expression attend encore.

En mode Modifier, posez la souris sur une note pour lire son nom, sa mesure et son temps (« D5 · mesure 14, temps 2 »).
*Options ▸ Accessibilité ▸ Sous la souris* désactive cela.

**Faites un clic droit** sur la partition, ou appuyez sur la touche **Menu**, pour voir ce qu'on peut faire à cet endroit : jouer à partir d'ici,
boucler à partir de cette mesure ou jusqu'à elle ; en mode Lire, aussi travailler le morceau, et en mode Modifier, transposer, écrire des mots,
remplacer par un silence ou dupliquer. Tant qu'un outil est en main, un clic droit le pose à la place.

### Sélectionner

- Cliquez sur une note ou un silence pour le sélectionner. Un clic sur une note la fait aussi entendre.
- Tracez un rectangle sur la portée pour sélectionner tout ce qu'il touche.
- **Maj** ou **Ctrl** et un clic ajoute une note à la sélection ou l'en retire.
- **Ctrl+A** sélectionne toutes les notes et tous les silences (*Édition ▸ Sélectionner toutes les notes*).
- Cliquez sur la portée vide, sans valeur de note choisie dans la palette, pour désélectionner.

**Où Lecture commence.** En mode **Lire**, quand la musique est arrêtée ou en pause, un clic sur une note ou sur la portée vide y déplace le curseur de lecture, et Lecture part de là. En mode **Modifier**, les clics sélectionnent et laissent le curseur où il est ; *Jouer à partir d'ici*, dans le menu d'un clic droit, et la [bande au-dessus de la barre du bas](playback.md#jouer-une-partition) le déplacent. Le pointeur montre ce que fera un clic : une croix là où il écrit une note, la flèche simple partout ailleurs (sur une note, il sélectionne ; sur la portée vide, il déplace le curseur de lecture en mode Lire). Le curseur du texte sert au texte que vous tapez, jamais à la portée.

### Déplacer

- Avec l'outil **Déplacer** armé (la main du groupe **Souris**), appuyez sur une note et faites-la glisser vers le haut ou le bas. Elle avance degré par degré sur la portée ; la lâcher change la hauteur dans le texte. Avec plusieurs notes sélectionnées, appuyez sur l'une d'elles pour les déplacer toutes.
- **Haut** et **Bas** déplacent la sélection d'un degré. **Ctrl+Haut** et **Ctrl+Bas** la déplacent d'une octave.
- Faites glisser une note **horizontalement** vers un autre temps de sa voix, et verticalement dans le même mouvement pour changer sa hauteur. Lorsqu'elle fait partie de plusieurs notes sélectionnées qui se suivent, elles se déplacent ensemble : elle prend la place de la note ou du silence de même durée, son ancien emplacement devient un silence et la mesure reste complète. Un seul Annuler revient en arrière. Pour un déplacement dans le temps, faites glisser la note horizontalement de plus que sa largeur ; un mouvement surtout vertical ne change que la hauteur.

### La palette

La palette se trouve au-dessus de la portée, dans les onglets du ruban :

- **Écrire** : le mode souris, les mesures, les annotations, le presse-papiers et les mots (paroles).
- **Notes** : valeurs de notes, silences et altérations (sur Android, ils restent dans Écrire).
- **Signes** : tout ce qui s'écrit sur les notes pour être joué et lu : articulations, ornements, nuances, cordes et vents, doigtés, octave, expression, tempo, reprises et pédales.
- **Partition** : la configuration de la pièce : clé, tonalité, chiffrage de mesure et titres.
- **Instruments** : ajouter la portée d'un instrument, vérifier les étendues, extraire une partie et transposer.
- **Affichage** : le zoom, la façon dont la partition est affichée, les pages et le texte.

Nouveau, Ouvrir, Sauvegarder, Annuler et Rétablir se trouvent tout à gauche, avant les onglets, et Importer, Enregistrer et Exporter tout à droite, sur chaque onglet. **Couper**, **Copier**, **Coller**, **Dupliquer**, **Supprimer** et **Transposer** se trouvent après Annuler et Rétablir, grisés tant qu'aucune note n'est sélectionnée. Dans une fenêtre étroite, Importer, Enregistrer et Exporter n'affichent que leur icône, et ces six boutons cèdent la place aux onglets ; le menu *Édition* les contient aussi.

### Annotations

Dans l'onglet **Écrire**, choisissez **À main levée** dans **Annotations** puis faites glisser pour
dessiner, ou choisissez **Bloc de texte** puis cliquez pour saisir plusieurs lignes. Les blocs de
texte reviennent à la ligne au bord droit de la page. **Bloc LaTeX** accepte un fragment de texte
LaTeX, y compris une formule comme `$x^2$` ; sa création ou sa modification demande un programme LaTeX :
celui indiqué dans les Options (Général ▸ LaTeX), sinon `pdflatex` ou `xelatex` s'ils sont installés. S'il n'y en a aucun, Euterpes sous Windows propose de télécharger un petit programme (Tectonic), seulement si vous acceptez ; il va chercher sur internet, la première fois, les paquets TeX dont un bloc a besoin. Activer un outil ici passe de Lire à Modifier, et Annuler retire une marque. Sélectionnez **Déplacer annot.** pour faire glisser une marque,
double-cliquez sur un bloc de texte ou LaTeX pour le modifier, ou sélectionnez-le puis appuyez sur
Suppr pour le retirer. Cliquez avec le bouton droit ou appuyez sur Échap pour arrêter l'outil.

Choisissez **À main levée** pour activer les réglages de couleur, d'épaisseur (en interlignes) et
d'opacité du stylo dans **Écrire ▸ Annotations**. L'épaisseur par défaut est 0,2 ; les flèches font
varier l'épaisseur de 0,1 et l'opacité de 10 %. Chaque trait conserve ses propres réglages, y compris
dans les exports rendus.

**Encre en texte**, affiché sous la couleur du stylet tant que **À main levée** est choisi, lit tout ce que vous avez écrit depuis que vous avez choisi le stylet, et les mots s'affichent pour que vous les corrigiez ; **OK** les place en bloc de texte là où était l'écriture, **Annuler** la laisse, et une annulation rend les traits. La lecture se fait sur votre ordinateur, par le lecteur de mots fourni avec Euterpes. Il lit les lettres latines et grecques, le chinois et le japonais, pas le cyrillique, l'arabe ni le coréen.

**Texte sur note** et **Émoji sur note**, dans le même groupe, ajoutent des marques au-dessus d'une
note plutôt que de placer librement des blocs d'annotation sur la page.

Sur Android, utilisez **Écrire ▸ Annotations** pour dessiner ou placer un bloc de texte ou LaTeX. Choisissez
**Déplacer les annotations** pour sélectionner et faire glisser une marque ; utilisez les commandes
de modification et de suppression pour la marque choisie. La boîte de dialogue **Stylo** règle la
couleur, l'épaisseur et l'opacité. Un téléphone n'a pas de programme LaTeX : il dessine donc
lui-même un bloc LaTeX, ses formules (`$…$`, `$$…$$`, `\[…\]`, `equation`, `align`, `gather`) en
MathML par la vue web du téléphone, et ses mots avec les commandes de texte courantes (`\textbf`,
`\emph`, tailles, accents, `\\`, listes). Le reste est refusé en disant ce que c'était, pour que vous
le corrigiez. Le bloc est gardé comme une image de la même taille que celle de l'ordinateur, il
s'affiche donc pareil sur les deux ; les formules peuvent différer un peu de celles de TeX.

Les annotations sont sauvegardées séparément, à côté de la partition, dans
`<nom du fichier de partition>.annotations.json` ; gardez les deux fichiers ensemble. Elles ne sont
pas du texte LilyPond et ne participent pas à l'annulation du texte de partition. Voir les
[exports](import-export.md#exporter) pour savoir quels formats les contiennent. Sur ordinateur, une
marque reste avec la note la plus proche d'elle quand de la musique est ajoutée ou supprimée avant
cette note.

Cliquez sur un symbole pour l'activer, puis sur les notes où il va, ou faites-le glisser sur une note. Appliquer une deuxième fois le même signe, les mêmes mots, le même émoji ou la même lettre de repère le retire. Une altération change la seule note de l'accord sur laquelle vous cliquez. **Paroles** et **Accord** fonctionnent de la même façon : cliquez sur le bouton, puis sur une note, et tapez. Une tonalité, une clé ou un chiffrage de mesure peut être déposé n'importe où dans une mesure.

| Groupe | Symboles |
|---|---|
| Valeurs de notes | ronde, blanche, noire, croche, double croche, triple croche (touches 1 à 6) |
| Point | point (.), dans le groupe *Note* après les valeurs : il allonge la note de la moitié de sa valeur |
| Silences | un silence de même durée (Suppr) ; pause, demi-pause, soupir, demi-soupir, quart de soupir et huitième de soupir, qui transforment la sélection en silence de cette valeur |
| Altérations | dièse (+), bémol (-), bécarre (=), double dièse, double bémol ; l'altération imprimée de toute façon (!), ou entre parenthèses par précaution (?). Un bécarre sur une note qui n'en a pas imprime un bécarre de rappel. |
| Articulations | legato : une liaison de phrasé de la première note cliquée à la dernière (sur des notes qui ont déjà une liaison, une liaison de phrase, `\(` … `\)`) ; staccato, staccatissimo, accent, tenuto, marcato, portato ; point d'orgue, court et long |
| Ornements | trille, mordant, trille « prall », gruppetto, arpège et césure. La lecture joue les notes des ornements. Un gruppetto écrit avec des altérations est dessiné avec elles. |
| Ligne de trille | **tr~** prend une première et une dernière note (cliquez d'abord sur la première, puis sur la dernière) : *tr* au-dessus de la première et une ligne ondulée jusqu'à la dernière. |
| Cordes et vents | coup d'archet tiré, coup d'archet poussé, harmonique, pizzicato claqué, son bouché, corde à vide et signe de respiration |
| Octave | 8va et 8vb : cliquez sur la première note, puis sur la dernière. Les notes sonnent comme avant et sont imprimées à une octave d'écart ; le même signe appliqué de nouveau aux mêmes notes le retire. |
| Nuances | de ppp à fff, sfz et fp ; crescendo et decrescendo, en soufflets ou en *cresc.* et *dim.* avec une ligne pointillée. La lecture les suit. Avec plusieurs notes sélectionnées, un seul soufflet va de la première à la dernière. Pour *p* < *f* : sélectionnez les notes, choisissez crescendo, puis cliquez sur la première note et choisissez *p*, et sur la dernière et choisissez *f*. |
| Expression | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, en italique à la note sélectionnée ; **Texte sur note**, le *T* des Annotations, écrit n'importe quels autres mots ; sa zone, comme celle des Titres, a un bouton **☺** qui ouvre une grille de symboles et d'émojis (signes musicaux, flèches, maths et grec, lettres accentuées, émojis) à cliquer dans le texte |
| Tempo | une indication de tempo à la note sélectionnée : un mot (Allegro, Andante… ou le vôtre), des noires par minute, ou les deux, écrit `\tempo "Allegro" 4 = 132` ; choisir un mot propose sa vitesse habituelle. *rit.*, *accel.* et *a tempo* en italique. |
| Reprises | barres de reprise, et reprise avec deux fins : s'active comme une liaison de phrasé ; cliquez sur la note où commence la reprise, puis sur celle où elle finit (avec deux fins, la mesure de cette dernière note est la première fin et la mesure suivante la seconde) ; segno ; coda ; *D.C. al Fine*, *D.S. al Coda* et *Fine* sur la note sélectionnée |
| Pédale | enfoncer la pédale forte (*Ped.*), la relâcher (✱), la changer (relâcher et enfoncer de nouveau) à la note sélectionnée ; la même indication appliquée de nouveau la retire. Les notes continuent de sonner jusqu'à ce que la pédale se relâche, et la pédale d'un piano tient les deux mains. La pédale de **sostenuto** (*Sost. Ped.*, et son relâchement) ne tient que les notes qui sonnent déjà quand elle s'enfonce. **Una corda** et **tre corde** mettent et relâchent la pédale douce : les notes frappées sous elle jouent plus doucement. Chaque pédale est indépendante : en régler une ne touche pas aux autres. L'outil de ligne de pédale dessine la pédale comme une ligne de la première note cliquée à la dernière. |
| Trémolo à deux notes | **a~b** prend deux notes de même valeur qui se suivent (cliquez sur la première, puis sur la seconde) et les écrit comme un trémolo entre elles, `\repeat tremolo` ; recommencer sur les deux mêmes notes le retire. Il est dessiné comme un seul élément et les deux notes sont jouées à tour de rôle. Cliquez plutôt sur la dernière note d'une suite plus longue, et la suite est prise deux par deux, un trémolo pour chaque paire, comme les parties de cordes écrivent un trémolo qui se déplace. |
| Deuxième voix | **2nd** met la mesure de la note cliquée à deux voix : la mesure reste telle quelle, et une deuxième voix, avec les hampes vers le bas, contient un silence dans lequel vous cliquez pour écrire des notes. |
| Triolets et notes d'agrément | **Triolet** divise une note en un triolet de même durée. Les deux outils de notes d'agrément en écrivent une avant une note, un degré au-dessus. |
| Doigtés | nombres de 0 à 5 au-dessus d'une note, placés depuis le groupe Doigtés de l'onglet Signes sur la note cliquée ; échangés par MusicXML |
| Glissando | une ligne d'une note à la suivante, jouée comme un glissé à travers les demi-tons intermédiaires ; se place depuis l'onglet Signes |
| Trémolo | des traits en travers de la hampe, joués comme la note répétée ; se place depuis l'onglet Signes en croches, doubles croches ou triples croches. Un trémolo entre deux notes est le trémolo à deux notes ci-dessus. |
| Césure et respiration | une césure est dessinée à travers la ligne du haut et s'entend comme un temps de silence ; un signe de respiration s'entend comme une brève coupure avant la note suivante. Les deux sont dans l'onglet Signes. |
| Barres de mesure | doubles barres et barres finales, écrites à la fin de la mesure de la note cliquée |
| Clés | sol, ut quatrième ligne (ténor), fa, ut troisième ligne (alto) |
| Chiffrages de mesure | 2/4, 3/4, 4/4, 6/8, 5/4, 7/8, et *Un autre chiffrage de mesure…* pour tout autre, comme 3+2/8 |

Choisir une valeur de note la donne aux notes sélectionnées, et **les nouvelles notes prennent cette valeur**.

### Écrire de nouvelles notes

- Avec une valeur de note choisie, cliquez sur un endroit vide de la portée : une note y est écrite, dans un silence ou après la dernière note. Au-dessus ou au-dessous de la portée, les lignes supplémentaires dont la note aurait besoin sont dessinées en transparence sous le pointeur, pour que vous voyiez où elle tombera avant de cliquer.
- Appuyez sur **A** à **G** pour ajouter cette note après la sélection, à la valeur choisie.
- Déposez une valeur de note depuis la palette sur la portée pour en écrire une là où vous la déposez.

### Modifier plusieurs notes

Sélectionnez, puis :

| Pour | Faites |
|---|---|
| Copier, couper, coller | **Ctrl+C**, **Ctrl+X**, **Ctrl+V**. Les notes se collent après la note sélectionnée. |
| Dupliquer | **Ctrl+D** colle une copie juste après la sélection. |
| Supprimer | **Suppr** ou **Effacement** transforme les notes en silences. |
| Transposer | *Édition ▸ Transposer…* (**Ctrl+Maj+T**), d'un intervalle, vers le haut ou le bas, ou *Vers une tonalité*, pour les notes sélectionnées ou toute la partition. |
| Titres | *Partition ▸ Titres*, ou double-cliquez sur les titres en tête de la page : la dédicace, le titre, le sous-titre, le compositeur et le numéro de catalogue (*Op.*, *BWV*), écrits dans le `\header`. Une image au-dessus du nom du compositeur reste. Un seul Annuler défait la modification. |

Chacune est une seule étape d'annulation, et aucune note hors de la sélection ne change.

Toutes se trouvent aussi dans le menu *Édition*.

## Mesures entières

Activez un outil **Mesure** (*Écrire ▸ Mesures*) : **Toutes les portées**, ou **Cette portée** pour déplacer la musique d'une seule portée. Un **⊕** apparaît au-dessus de chaque barre de mesure (au-dessus de chaque portée avec *Cette portée*) : cliquez dessus pour y écrire une mesure vide. **Faites glisser** une mesure sur une autre pour la déplacer à cet endroit. Cliquez sur une mesure pour la choisir ; **Maj** et un clic sur une autre mesure choisit toutes les mesures entre les deux, et faire glisser l'une d'elles les déplace toutes. Utilisez ensuite *Actions sur la mesure* sous les deux outils, ou les touches :

| Pour | Faites |
|---|---|
| Insérer une mesure vide avant elle | **Inser** |
| Ajouter une mesure vide à la fin | *Actions sur la mesure ▸ Ajouter une mesure vide à la fin* |
| La dupliquer | **Ctrl+D** |
| La supprimer | **Suppr** |
| La vider, en laissant des silences | *Actions sur la mesure ▸ La vider (silences)* |
| La déplacer plus tôt ou plus tard | **Alt+Gauche**, **Alt+Droite** |

Sur une seule portée, une mesure insérée, dupliquée ou supprimée déplace la musique suivante de cette portée, et des silences comblent la fin de la portée qui se retrouve plus courte. Les signes écrits entre les mesures, comme un changement de tonalité ou un signe de reprise, restent où ils sont quand les mesures bougent. Chaque action s'annule en une seule étape.

Chaque modification est vérifiée : à moins que chaque mesure de chaque portée ne contienne alors exactement ses notes, rien n'est modifié et la barre du bas le signale. Cela arrive avec certaines partitions écrites de façon inhabituelle, comme des voix qui traversent les barres de mesure ou `\parallelMusic`, et quand un déplacement mettrait une mesure à la place d'une mesure d'une autre durée. Modifiez ces mesures dans le texte.

## Tonalités, chiffrages de mesure et clés

Faites glisser une clé ou un chiffrage de mesure de la palette sur une note pour mettre `\clef` ou `\time` avant elle. Pour une nouvelle tonalité, choisissez-en une dans le groupe **Tonalité** de l'onglet Partition et cliquez sur une note (sept tonalités courantes, ou *Une autre tonalité…* pour les trente) ; elle est écrite `\key d \major` au début de cette mesure. Un changement de tonalité ou de chiffrage de mesure va à toutes les portées de la partition, et la portée d'un instrument transpositeur reçoit la tonalité qu'il lit (ré majeur en sons réels est mi majeur pour une clarinette en si bémol) ; une clé ne change que sa propre portée. Ajoutez des portées d'instruments entières avec **Ajouter un instrument** de l'onglet Instruments ([Composition](composition.md)).

## Jouer pendant l'écriture

Lancez la lecture à tout moment : **Espace** pendant que vous travaillez sur la partition, **Ctrl+Espace** partout, dans le texte aussi. Les portées sans aucune note dans une ligne sont omises de cette ligne, comme le demande le prélude de Rachmaninov, et les clics trouvent toujours la bonne portée.

Les lignes de la partition sont espacées selon ce qui est dessiné : lorsqu'une note, une marque ou un
mot d'une portée touche ceux de la portée du dessous, la ligne est redessinée avec assez d'espace.
Le nom d'un instrument figure à gauche de la première ligne, et son nom court, si le fichier en
donne un, à gauche des suivantes, en dehors des accolades ; un nom de
plusieurs mots passe sur deux lignes lorsque cela rétrécit sa colonne. Un mot qu'une liaison de
phrasé traverserait est écarté, et un signe d'octave portant sur plusieurs voix d'une même portée
n'est dessiné qu'une fois.

## Les pages de la partition

La partition peut afficher une page à la fois (**Affichage ▸ Afficher une page à la fois**, Ctrl+Maj+P), en tournant les pages avec **Ctrl+Gauche** et **Ctrl+Droite** ou avec les flèches de page au-dessus de la partition, ou suivre le curseur sur une seule ligne de musique. Une page est une feuille de papier : *Options ▸ Vue partition ▸ Papier* le choisit (A3, A4, A5, Letter, Legal ou Tabloid, une feuille mesurée vous-même en millimètres, en portrait ou en paysage), et les pages se coupent aux barres de mesure, si bien qu'une ligne de musique n'est jamais coupée en deux. Le papier est A4 avec des marges de 2 cm tant que vous n'en choisissez pas un autre ; *Ajuster à la fenêtre* donne plutôt aux pages la taille de la fenêtre.

*Affichage ▸ Ajuster à la largeur* (**Ctrl+0**) règle le zoom pour que les lignes d'une page remplissent la fenêtre d'un bord à l'autre, les marges de la page restant hors de vue. **Ctrl** et la molette zooment aussi, et la note sous le pointeur reste où elle est.

La page à l'écran est un aperçu de l'impression : *Exporter en PDF* dispose ses pages sur le même papier, à la taille à laquelle une imprimante les imprimerait.

## Gravure de qualité imprimerie

La portée que vous modifiez est la gravure rapide propre à Euterpes. Si [LilyPond](https://lilypond.org/) est installé, *Exporter* propose aussi des PDF, PNG et SVG gravés par LilyPond, et un aperçu avant impression. LilyPond est cherché aux endroits habituels ; sinon, indiquez où il se trouve dans les Options. Quand LilyPond ne peut pas graver une partition, une fenêtre montre ce qu'il a dit, avec un bouton **Aller à la ligne**. Voir [Gravure avec LilyPond](lilypond.md).

## Sécurité

Les fichiers LilyPond peuvent contenir des programmes (Scheme). Le lecteur propre à Euterpes ne les exécute pas, mais LilyPond le fait quand il grave. Ne gravez pas une partition venant de quelqu'un en qui vous n'avez pas confiance sans l'avoir lue.
