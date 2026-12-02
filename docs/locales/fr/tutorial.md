# Tutoriel : vos 30 premières minutes

Une visite pratique. Chaque étape dit quoi faire et ce que vous devriez voir. Les étapes *facultatives* demandent un clavier MIDI, un microphone ou un instrument ; passez-les si vous n'en avez pas.

Vous préférez un jeu ? *Help ▸ Orpheus' Journey* enseigne les mêmes compétences sous forme de courte aventure.

## 1. Installer et ouvrir la première partition

1. Téléchargez **Euterpes-Setup.exe** depuis la [dernière version](https://github.com/DutraIRS/Euterpes/releases/latest) et lancez-le.
2. Démarrez Euterpes.

**Vous devriez voir** la page Write avec le *Song of Seikilos*, le plus ancien chant complet connu : texte LilyPond à gauche, portée à droite. Si une fenêtre demande où placer votre bibliothèque, acceptez pour l'instant la suggestion.

![La page Write](../../../website/assets/screenshots/write-light.png)

## 2. L'écouter

Appuyez sur **Ctrl+Espace** ou sur le bouton vert Play, en bas à gauche.

**Vous devriez voir** un curseur traverser la portée pendant que la musique joue. **Ctrl+Espace** de nouveau met en pause ; **Ctrl+.** arrête et revient au début.

Essayez la zone **Tempo** à côté de Play : 50 joue à demi-vitesse. La partition ne change pas ; seule la lecture est plus lente.

## 3. Garder le tempo

Cliquez sur le bouton **Metronome** de la barre du bas : le métronome se met à battre. Appuyez sur Play : il bat maintenant avec la musique. Un nouveau clic l'arrête. Sa petite flèche ouvre la page du métronome et le décompte.

**Vous devriez voir** un petit pendule osciller à côté du bouton Metronome tant qu'il bat, et entendre un clic à chaque temps, accentué sur le premier de chaque mesure.

## 4. Changer une note dans le texte

1. Dans le texte, trouvez une note comme `d4` et changez-la en `e4`.
2. Cessez de taper un instant.

**Vous devriez voir** la note se déplacer sur la portée. La partition suit le texte un instant après votre pause.

## 5. Casser le texte et le réparer

Tapez `zz4` quelque part entre les notes.

**Vous devriez voir** ce non-sens souligné dans le texte. Laissez la souris dessus pour lire ce qui ne va pas. La barre du bas compte les problèmes ; cliquez sur son signe pour aller au suivant. Supprimez `zz4` et le trait disparaît. Tout le reste a continué de sonner et de s'afficher : Euterpes garde ce qu'il ne sait pas lire, et vous le dit.

## 6. Cliquer sur une note

Une pièce s'ouvre en **Lire**, où cliquer sur une note ne fait que placer le début de la lecture, afin de ne rien modifier accidentellement. Appuyez sur **E**, ou sur le bouton en forme de crayon à côté d'Annuler, pour passer en **Modifier**. Cliquez ensuite sur une tête de note de la portée.

**Vous devriez voir** la note en surbrillance et son texte sélectionné dans l'éditeur. Cela marche aussi dans l'autre sens : déplacez le curseur du texte et la note correspondante s'allume.

## 7. Faire glisser une note

En mode Modifier, choisissez **Déplacer**, la main de l'onglet Écrire. Appuyez sur une tête de note et faites-la glisser vers le haut ou le bas.

**Vous devriez voir** un fantôme de la note avancer sur la portée. Relâchez : le texte change (autre lettre ou autre octave), et **Ctrl+Z** l'annule en une étape. Aucune autre note du fichier ne change.

## 8. Utiliser la palette

Cliquez sur un symbole du ruban au-dessus de la portée pour l'activer : une autre valeur (dans l'onglet Notes), un silence, un point, un dièse, un staccato (Signes), *mf*. Il reste enfoncé, et une ligne sous le ruban indique ce qui est activé. Cliquez ensuite sur chaque note qui doit le recevoir, ou faites glisser le symbole sur une note. Cliquez une seconde fois sur le même symbole, ou sur **Arrêter**, pour le désactiver.

Avec une valeur activée, cliquez sur un endroit vide de la portée pour y écrire une note.

**Vous devriez voir** le texte changer en conséquence. Essayez aussi le clavier : avec une note sélectionnée, **Haut** et **Bas** la déplacent d'un degré, **Ctrl+Haut** d'une octave, **3** en fait une noire, **.** ajoute un point, **+** un dièse, **Suppr** la remplace par un silence. Les lettres **A** à **G** ajoutent une note après elle. Voyez [Écrire de la musique](writing.md).

## 9. Sélectionner, copier et transposer

1. Tracez un rectangle sur plusieurs notes. (Maj ou Ctrl et clic ajoute ou retire une note ; **Ctrl+A** sélectionne tout.)
2. Appuyez sur **Ctrl+C**, cliquez sur une note plus loin et appuyez sur **Ctrl+V**.
3. Choisissez *Edit ▸ Transpose…*, puis *By an interval*, *Up*, *Major second* et appliquez à *The selected notes*.

**Vous devriez voir** la copie collée après la note cliquée et les notes sélectionnées un ton plus haut. Chaque action est une étape d'annulation.

## 10. Masquer le texte

Appuyez sur **Ctrl+T**, ou sur le premier bouton de la barre d'outils.

**Vous devriez voir** le texte glisser vers la gauche et la partition occuper toute la page. **Ctrl+T** le ramène tel que vous l'avez laissé.

## 11. Enregistrer et exporter

Appuyez sur **Ctrl+S** et nommez la partition. Puis cliquez sur **Export** dans la barre d'outils.

**Vous devriez voir** un menu : PDF, PNG, SVG, MIDI, WAV, MP3, MusicXML et une copie en LilyPond. Choisissez *Export as PDF* et ouvrez le fichier.

## 12. S'exercer

Ouvrez **Practice** (**Ctrl+2**). Choisissez votre partie, par exemple *Right hand*, laissez l'entrée sur *On-screen and computer keys* et appuyez sur **Start practicing**.

![La page Practice](../../../website/assets/screenshots/practice-light.png)

Jouez la note en surbrillance sur le clavier à l'écran (ou la rangée A, S, D, F… du clavier). Avec *Wait for me*, la musique attend que vous jouiez la bonne note.

**Vous devriez voir** la musique s'arrêter à chaque note et repartir quand vous la jouez. À la fin, un résumé indique combien de notes vous avez trouvées et combien étaient à temps. Avec un clavier MIDI, choisissez-le sous *You play on*.

## 13. Répéter une mesure difficile

Maintenez **Alt** et faites glisser sur deux ou trois mesures, puis appuyez sur le bouton Loop de la barre du bas. Cochez *Start slower, then speed up* pour commencer à 60 pour cent et gagner 10 pour cent à chaque passage.

**Vous devriez voir** les mesures grisées et la musique revenir à leur début à chaque fois. Voyez [S'exercer](practice.md).

## 14. Accorder un instrument (facultatif)

Ouvrez **Tuner** (**Ctrl+3**). Choisissez un instrument, par exemple *Violin*, et appuyez sur **Play tone** pour entendre la note d'une corde. Ou appuyez sur **Listen** et jouez une corde.

![La page Tuner](../../../website/assets/screenshots/tuner-light.png)

**Vous devriez voir** une aiguille qui se centre quand la corde est juste, avec le nom de la note et les cents au-dessus ou au-dessous.

## 15. Faire le tour

- **Metronome** (**Ctrl+4**) : un clic autonome avec tempo tapé.
- **Composition** (**Ctrl+5**) : ajoutez une portée de flûte, de violoncelle et plus.
- **Library** (**Ctrl+6**) : les morceaux que vous gardez. *Open to practice* en ouvre un.
- *View ▸ Theme* : essayez Dark ou Sepia.

## Et ensuite ?

- [Écrire de la musique](writing.md) pour tout ce que fait l'éditeur de portée.
- [Import et export](import-export.md) pour ouvrir un fichier MusicXML ou MIDI.
- [Raccourcis clavier](keyboard-shortcuts.md).
