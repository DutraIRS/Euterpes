# L'accordeur

Ouvrez **Accordeur** (**Ctrl+3**).

![La page Accordeur](../../../website/assets/screenshots/tuner-light.png)

## Accorder à l'aiguille

L'accordeur est un cadran. Son anneau extérieur est une roue de notes : celle dans le viseur supérieur est la cible ; les notes à un demi-ton de chaque côté se trouvent à 45°, afin que la suivante reste visible. Tournez la roue en la faisant glisser, en cliquant sur une note près du viseur, avec les flèches (gauche et droite pour un demi-ton, haut et bas pour une octave) ou avec les boutons ronds : *‹‹* octave inférieure, *‹* demi-ton inférieur, *›* demi-ton supérieur, *››* octave supérieure. Chaque note affiche son nom, son octave et son autre orthographe : *C4 / B♯3*, *C♯4 / D♭4*. Les noms suivent *Options ▸ Général ▸ Noms des notes* : en solfège, ils sont en solfège, et en lettres allemandes, B bécarre s'écrit H (et B est B♭).

Dans la roue, l'aiguille indique les cents et le bouton rond **Écouter** se trouve au centre. Appuyez sur **Écouter** et jouez une note à la fois. L'accordeur montre :

- le **nom de la note** au centre ;
- une **aiguille** sur un arc de -50 à +50 cents, à gauche si la note est trop basse et à droite si elle est trop haute ;
- l'écart en **cents**.

À moins de 5 cents, l'aiguille entre dans la zone verte : l'accord est juste. Appuyez sur **Arrêter l'écoute** pour terminer.

L'accordeur écoute le microphone, ouvert uniquement pendant l'écoute. Le son est analysé aussitôt et jamais conservé. Si le microphone est coupé dans la barre inférieure, le bouton l'indique ; cliquez dessus pour autoriser l'écoute.

## Accorder à l'oreille : le son de référence

**Son long** maintient la note de la roue au diapason (La4) choisi ; **Arrêter le son** l'interrompt. **Frapper** la fait entendre une fois, puis s'éteindre. Les deux boutons ont la même largeur.

**Accordage de.** La liste choisit ce que vous accordez : *N'importe quelle note* accorde ce que vous jouez, avec la roue. *Guitare*, *Guitare basse*, *Ukulélé*, *Violon*, *Alto* et *Violoncelle* listent leurs cordes à vide en accord standard ; choisissez une corde pour sélectionner sa note et tourner la roue jusqu'à elle.

**Frapper** fait entendre la note une fois, comme une corde frappée ou pincée : avec le son choisi sous *Instrument (soundfont)* s'il existe, sinon celui propre à l'instrument dans la soundfont, sinon une note simple.

**Instrument.** La liste sous **Instrument (soundfont)** donne un timbre au son tenu : note simple ou instrument de votre soundfont capable de tenir le son (orgues, cordes frottées, vents, nappes). Un piano, une guitare ou une cloche ne conviennent qu'à **Frapper**. Choisir violon, alto ou violoncelle sélectionne aussi son timbre. Une note tenue continue avec le nouveau son. Sans soundfont, seule la note simple est proposée ; ajoutez-en une dans *Options ▸ Son* ([Vos propres soundfonts](soundfonts.md)), ou choisissez-en une dans l'installateur.

## Note cible

Cochez **Définir comme note cible** pour verrouiller la roue : le glissement et les touches fléchées ne la tournent plus, tandis que les boutons ronds déplacent la note cible elle-même, et l'aiguille mesure l'écart à cette note ou corde, non à la plus proche. La bande verte couvre 5 cents de part et d'autre. Décochez pour faire suivre la roue aux notes jouées. Ce mode convient à une corde très désaccordée : il montre de combien tourner la cheville plutôt que le nom d'une autre note.

## Hauteur de référence

**La4 =** règle la fréquence du La au-dessus du Do central, de 400 à 480 Hz. Il nomme la note comme le fait *Noms des notes* (*La4 =* en solfège). La valeur par défaut est 440 Hz ; 415 Hz convient à de nombreux ensembles baroques. La note et l'aiguille suivent cette valeur.

## Pendant l'accordage

**Évolution de l'accordage** trace l'écart en cents depuis le début, à gauche, jusqu'à maintenant, à droite, avec le temps dessous. Une lente dérive (une flûte qui monte en se réchauffant, par exemple) apparaît ainsi en pente, quelle que soit la durée. Sous le graphique, le bilan indique durée, part du temps juste et direction de la dérive en cents par minute. Il tient compte de toutes les mesures, pas seulement des dernières minutes. Les écarts supérieurs à 50 cents, par exemple lorsqu'une corde reste loin de sa cible, ne sont pas comptés comme accordage.

À l'arrêt de l'écoute, le bilan reste sous *Dernière session* jusqu'à la reprise. Rien n'est conservé sur l'accordage, pas même les nombres.
