# Enregistrer en notation

Jouez un morceau et Euterpes l'écrit. Ouvrez **Fichier ▸ Enregistrer depuis le clavier ou le microphone…** ou appuyez sur **Enregistrer** à droite du ruban.

1. **Jouer avec** : touches à l'écran et du clavier (A S D F… pour les touches blanches, Z et X pour changer d'octave), clavier MIDI (appuyez sur *Rechercher les claviers* s'il manque) ou microphone, qui entend une note à la fois.
2. Choisissez le **tempo**, le **chiffrage de mesure**, l'activation du **métronome**, le nombre de mesures de **décompte** et, sous **Quantifier le rythme à**, la valeur de note la plus brève que la partition utilisera.
3. Appuyez sur **Démarrer**, jouez après le décompte, puis sur **Arrêter et créer la partition**.

Le résultat s'ouvre comme nouvelle partition non sauvegardée : sauvegardez-la pour la conserver. Il est noté comme un MIDI importé. Les positions sont arrondies à la grille choisie, les notes simultanées deviennent des accords, le jeu à deux mains produit deux portées, les notes longues sont liées entre mesures, une note relâchée un peu tôt (moins d'une croche avant la suivante, après les trois quarts de sa durée) dure jusqu'à la suivante, les écarts plus longs deviennent des silences et l'armure est déduite des notes. La partition est du texte LilyPond simple : vous pouvez tout nettoyer à la main ou enregistrer de nouveau.

Sans métronome, il n'y a pas de décompte : la première note ouvre la première mesure, et le tempo choisi sert toujours de référence au rythme.

L'application Android a aussi *Enregistrer*, avec les mêmes choix et la même notation ; voir [Android](android.md).

## Confidentialité et limites

Le son du microphone est analysé pendant le jeu et jamais enregistré. Les notes jouées restent seulement en mémoire, jusqu'à ce que vous sauvegardiez la partition. Une prise s'arrête après vingt minutes, et la partition l'indique.

## Pas encore disponible

Les triolets ne sont pas proposés : ils seraient arrondis à la double croche la plus proche.
