# Tutoriel : vos 30 premières minutes

Une visite pratique. Chaque étape dit quoi faire et ce que vous devriez voir. Les étapes *facultatives* demandent un clavier MIDI, un microphone ou un instrument ; passez-les si vous n'en avez pas.

Vous préférez un jeu ? *Aide ▸ Le voyage d'Orphée* enseigne les mêmes compétences sous forme de courte aventure.

## 1. Installer et ouvrir la première partition

1. Téléchargez **Euterpes-Setup.exe** depuis la [dernière version](https://github.com/DutraIRS/Euterpes/releases/latest) et lancez-le. Sous Linux, prenez l'un des paquets Linux sur la même page ; voir [Premiers pas](getting-started.md#install).
2. Démarrez Euterpes.

**Vous devriez voir** la page Écrire avec l'*Épitaphe de Seikilos*, le plus ancien chant complet connu : texte LilyPond à gauche, portée à droite. Si une fenêtre demande où placer votre bibliothèque, acceptez pour l'instant la suggestion.

![La page Écrire](../../../website/assets/screenshots/write-light.png)

## 2. L'écouter

Appuyez sur **Ctrl+Espace** ou sur le bouton vert Lecture, en bas à gauche.

**Vous devriez voir** un curseur traverser la portée pendant que la musique joue. **Ctrl+Espace** de nouveau met en pause ; **Ctrl+.** arrête et revient au début. Pendant que vous travaillez sur la partition, la touche **Espace** seule fait de même.

Essayez la zone **Tempo** à côté de Lecture : à 50, la musique joue à demi-vitesse. La partition ne change pas ; seule la lecture est plus lente.

## 3. Garder le tempo

Cliquez sur le bouton **Métronome** de la barre du bas : le métronome se met à battre. Appuyez sur Lecture : il bat maintenant avec la musique. Un nouveau clic l'arrête. Sa petite flèche ouvre la page Métronome et règle le décompte.

**Vous devriez voir** un petit pendule osciller sur le bouton Métronome tant qu'il bat, et entendre un clic à chaque temps, accentué sur le premier de chaque mesure.

## 4. Changer une note dans le texte

1. Dans le texte, trouvez une note comme `d4` et changez-la en `e4`.
2. Cessez de taper un instant.

**Vous devriez voir** la note se déplacer sur la portée. La partition suit le texte un instant après votre pause.

## 5. Casser le texte et le réparer

Tapez `zz4` quelque part entre les notes.

**Vous devriez voir** le texte invalide souligné. Laissez la souris dessus pour lire ce qui ne va pas. La barre du bas compte les problèmes ; cliquez sur son signe pour aller au suivant. Supprimez `zz4` et le trait disparaît. Tout le reste a continué de sonner et de s'afficher : Euterpes garde ce qu'il ne sait pas lire, et vous le dit.

## 6. Cliquer sur une note

Une pièce s'ouvre en mode **Lire** (**Affichage**, l'œil du groupe *Souris* de l'onglet Écrire), où cliquer sur une note ne fait que placer le début de la lecture, afin de ne rien modifier accidentellement. Appuyez sur **E**, ou sur **Modifier**, le crayon juste en dessous, pour passer en mode **Modifier**. Cliquez ensuite sur une tête de note de la portée.

**Vous devriez voir** la note en surbrillance et son texte sélectionné dans l'éditeur. Cela marche aussi dans l'autre sens : déplacez le curseur du texte et la note correspondante s'allume.

## 7. Faire glisser une note

En mode Modifier, choisissez **Déplacer**, la main de l'onglet Écrire. Appuyez sur une tête de note et faites-la glisser vers le haut ou le bas.

**Vous devriez voir** un fantôme de la note avancer sur la portée. Relâchez : le texte change (autre lettre ou autre octave), et **Ctrl+Z** l'annule en une étape. Aucune autre note du fichier ne change.

## 8. Utiliser la palette

Cliquez sur un symbole du ruban au-dessus de la portée pour l'activer : une autre valeur (dans l'onglet Notes), un silence, un point, un dièse, un staccato (Signes), *mf*. Il reste enfoncé, le pointeur le porte au-dessus de la partition, et la barre du bas indique ce qui est activé. Cliquez ensuite sur chaque note qui doit le recevoir, ou faites glisser le symbole sur une note. Cliquez une seconde fois sur le même symbole, appuyez sur **Échap** ou faites un clic droit pour le désactiver. Sans rien en main, un clic droit ouvre un menu de ce qu'on peut faire à cet endroit.

Avec une valeur activée, cliquez sur un endroit vide de la portée pour y écrire une note.

**Vous devriez voir** le texte changer en conséquence. Essayez aussi le clavier : avec une note sélectionnée, **Haut** et **Bas** la déplacent d'un degré, **Ctrl+Haut** d'une octave, **3** en fait une noire, **.** ajoute un point, **+** un dièse, **Suppr** la remplace par un silence. Les lettres **A** à **D**, **F** et **G** ajoutent une note après elle (**E** bascule entre Lire et Modifier). Voir [Écrire de la musique](writing.md).

## 9. Sélectionner, copier et transposer

1. Tracez un rectangle sur plusieurs notes. (Maj ou Ctrl et clic ajoute ou retire une note ; **Ctrl+A** sélectionne tout.)
2. Appuyez sur **Ctrl+C**, cliquez sur une note plus loin et appuyez sur **Ctrl+V**.
3. Choisissez *Édition ▸ Transposer…*, puis *Par un intervalle*, *Haut*, *Seconde majeure* et appliquez à *Les notes sélectionnées*.

**Vous devriez voir** la copie collée après la note cliquée et les notes sélectionnées un ton plus haut. Chaque action est une étape d'annulation.

## 10. Masquer le texte

Appuyez sur **Ctrl+T**, cliquez sur la languette du séparateur entre le texte et la partition, ou appuyez sur **Texte** dans l'onglet Affichage.

**Vous devriez voir** le texte glisser vers la gauche et la partition occuper toute la page. **Ctrl+T** le ramène tel que vous l'avez laissé.

## 11. Sauvegarder et exporter

Appuyez sur **Ctrl+S** et nommez la partition. Puis cliquez sur **Exporter**, tout à droite du ruban.

**Vous devriez voir** un menu : PDF, PNG, JPEG, SVG, MIDI, WAV, FLAC, MP3, Ogg Vorbis, MusicXML et une copie en LilyPond. Choisissez *Exporter en PDF* et ouvrez le fichier.

## 12. S'exercer

Ouvrez la page **Exercice** (**Ctrl+2**). Dans le ruban, choisissez votre partie, par exemple *Main droite*, laissez **Réglages** sur *Touches à l'écran et du clavier* et appuyez sur **Commencer l'exercice**.

![La page Exercice](../../../website/assets/screenshots/practice-light.png)

Jouez la note en surbrillance sur le clavier à l'écran (ou la rangée A, S, D, F… du clavier). Avec *Attendez-moi*, la musique attend que vous jouiez la bonne note.

**Vous devriez voir** la musique s'arrêter à chaque note et repartir quand vous la jouez. À la fin, un résumé indique combien de notes vous avez trouvées et combien étaient à temps. Avec un clavier MIDI, appuyez sur **Réglages** et choisissez-le sous *Entrée*.

## 13. Répéter une mesure difficile

Maintenez **Alt** et faites glisser sur deux ou trois mesures, puis appuyez sur le bouton Boucle de la barre du bas. Cochez *Commencer plus lentement, puis accélérer* pour commencer à 60 pour cent et gagner 10 pour cent à chaque passage.

**Vous devriez voir** les mesures ombrées et la musique revenir à leur début à chaque fois. Voir [S'exercer](practice.md).

## 14. Accorder un instrument (facultatif)

Ouvrez la page **Accordeur** (**Ctrl+3**). Choisissez un instrument, par exemple *Violon*, et appuyez sur **Son long** pour entendre la note d'une corde. Ou appuyez sur **Écouter** et jouez une corde.

![La page Accordeur](../../../website/assets/screenshots/tuner-light.png)

**Vous devriez voir** une aiguille qui se centre quand la corde est juste, avec le nom de la note et les cents au-dessus ou au-dessous.

## 15. Faire le tour

- **Métronome** (**Ctrl+4**) : un clic autonome, dont on peut taper le tempo.
- **Bibliothèque** (**Ctrl+5**) : les pièces que vous gardez. *Ouvrir ce morceau* en ouvre une.
- **Rythme**, **Déchiffrage** et **Dictée**, les onglets à côté d'Exercice sur la page Exercice : jouer un rythme en mesure, jouer quelques mesures à vue, ou noter une mélodie entendue. Voir [S'exercer](practice.md).
- *Affichage ▸ Thème du programme* : essayez Sombre ou Sépia.

## Et ensuite ?

- [Écrire de la musique](writing.md) pour tout ce que fait l'éditeur de portée.
- [Import et export](import-export.md) pour ouvrir un fichier MusicXML ou MIDI.
- [Raccourcis clavier](keyboard-shortcuts.md).
