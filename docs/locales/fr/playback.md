# Lecture et métronome

Euterpes convertit les événements de partition pris en charge en notes minutées pour la lecture. Les positions musicales écrites utilisent des valeurs rationnelles exactes en interne ; leur conversion en secondes a lieu à la frontière audio. Le transport prend en charge les commandes et le minutage de base, tandis que le métronome fournit des grilles de clics et des outils de tempo.

## Lecture

Connectez un périphérique de sortie audio avant de lancer la lecture. L’application planifie les notes synthétisées en fonction de l’horloge du flux audio, afin que le son audible et le curseur de partition partagent une référence temporelle. Les sons d’instruments disponibles sont synthétisés ; il ne s’agit pas d’une bibliothèque orchestrale échantillonnée.

L’implémentation actuelle hérite des limites de l’analyseur de partition et du modèle de lecture. La syntaxe de partition, les articulations, les nuances ou les détails d’instrument non pris en charge peuvent ne pas être rendus comme prévu. Lorsque la représentation en direct diffère, utilisez la partition source et la sortie LilyPond comme références faisant autorité pour la notation.

Les indications qui modifient le tempo sont jouées : *rit.*, *rall.* et *ritardando* ralentissent, tandis que *accel.* et *stringendo* accélèrent progressivement, de leur note jusqu'à *a tempo*, à la prochaine indication de tempo ou indication de ce type, à une double barre, une barre finale ou de reprise, ou à la fin. *poco* réduit le changement et *molto* l'augmente. Le métronome et l'exercice suivent ces variations.

**Lecture ▸ Solo** fait entendre une seule portée, par exemple une main d'une pièce pour piano ; **Toutes les parties** rétablit les autres, tout comme l'ouverture d'une autre pièce. Le son exporté contient toujours toutes les portées.

## Métronome

Le métronome peut produire des clics à partir du minutage de la partition ou fonctionner de façon autonome à un tempo choisi. Le moteur de minutage gère les temps adaptés à la métrique, les temps groupés, les levées et les décomptes. Les commandes exposées dans l’application actuelle peuvent être plus limitées que les capacités du moteur de minutage central.

## Pas encore une plateforme d’entraînement

L’évaluation d’une entrée MIDI, le suivi de hauteur par microphone et un accompagnement qui attend l’interprète sont des capacités prévues. Il ne faut pas supposer qu’elles sont disponibles dans l’application actuelle. Consultez [ROADMAP.md](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md) pour connaître l’orientation du projet et les notes de version pour les changements implémentés.
