# S'exercer

Ouvrez **Exercice** (**Ctrl+2**). Euterpes joue le reste de la musique pendant que vous jouez votre partie, puis donne le bilan.

![La page Exercice](../../../website/assets/screenshots/practice-light.png)

## Organisation

L'onglet **Exercice** du ruban (visible sur cette seule page, à côté d'Affichage) contient **Partie**, **Tempo**, **Entrée** et **Sur la partition**. Le panneau de gauche, à l'emplacement du texte sur la page Écrire, contient **Boucle**, **Commencer l'exercice**, **Bilan** et **À travailler ensuite**. Son onglet sur le séparateur le replie et le ramène, et faire glisser le séparateur règle sa largeur ; les deux sont mémorisés.

## Démarrer une séance

1. **Partie.** Choisissez la portée jouée : *Main droite*, *Main gauche*, une portée par le nom de son instrument (*Flûte*, *Cor en fa*), ou par son numéro et sa clé si elle n'en a pas. Une voix à la fois.
2. **Tempo.** Choisissez le comportement de la musique :
   - **Attendez-moi** s'arrête à chaque note jusqu'à ce qu'elle soit jouée. Les touches frappées avant que la musique n'atteigne une note ne comptent pas pour celle-ci, qu'elles soient justes ou fausses : la musique attend à chaque note, quel que soit le nombre de touches jouées en avance.
   - **Garder le tempo** continue au tempo réglé dans la barre du bas. Chaque note est jugée *juste*, *en avance*, *en retard*, *fausse* ou *manquée*.
3. **Entrée.** Choisissez *Touches à l'écran et du clavier*, un clavier MIDI (listé comme *MIDI : nom* ; **Rechercher de nouveau les claviers MIDI** actualise la liste) ou *Microphone (une voix)*.
4. Appuyez sur **Commencer l'exercice**, ou sur Lecture dans la barre du bas (**Ctrl+Espace**) : sur la page Exercice, cela démarre une séance. Arrêter (**Ctrl+.**) la termine, et le métronome avec elle. **Recommencer**, à côté d'Arrêter (**Ctrl+R**), reprend la séance depuis le début, ou depuis le début de la boucle, avec les marques effacées ; la séance inachevée n'est pas comptée dans votre historique.

**Vous devriez voir** le curseur aller sur votre première note. En Garder le tempo, chaque note est marquée sur la partition pendant que vous jouez, et quand vous arrêtez, un résumé indique combien de notes attendues vous avez trouvées et quelle part était à temps.

Aussi dans le groupe **Entrée** :

- **Faire entendre aussi ma partie** joue votre partie avec le reste.
- **Faire entendre les notes que je joue** fait sonner les notes que vous jouez (activé par défaut).
- **Toutes les octaves sont acceptées** accepte la bonne note dans n'importe quelle octave. Utile avec le microphone, ou pour une voix à une octave de distance.

### Touches à l'écran

Avec *Touches à l'écran et du clavier*, un piano apparaît. Cliquez dessus, ou jouez avec les touches de l'ordinateur : **A W S E D F T G Y H U J** forment une octave depuis Do, **K O L P ; '** la prolongent, **Z** et **X** descendent et montent d'une octave. Voir [Raccourcis clavier](keyboard-shortcuts.md#le-clavier-à-lécran).

### Microphone

Le microphone suit une voix à la fois. Il ne s'ouvre que pendant que l'exercice (ou l'accordeur) écoute, et ce qu'il entend n'est jamais conservé. Le bouton du microphone dans la barre du bas le coupe pour tout le programme. Voir [Confidentialité](privacy.md).

## Délai d'entrée

Chaque note arrive au programme avec quelques millisecondes de retard, variable selon l'entrée.

1. Appuyez sur le bouton Métronome près de la liste des entrées.
2. Tapez une note ou une touche en rythme avec les clics.
3. La distance médiane entre clic et frappe devient le délai d'entrée.

**Vous devriez voir** « Délai d'entrée : n ms. Il est réglé pour l'exercice. » Vous pouvez aussi le régler à la main dans *Options ▸ Délai d'entrée pendant l'exercice* (0 à 400 ms). Augmentez-le si les notes jouées à temps sont comptées en retard.

## Boucle

Répétez les mesures que vous trouvez difficiles.

**Le plus rapide :** sélectionnez les notes (cliquez sur l'une, Maj+clic sur une autre), puis appuyez sur le bouton **Boucle** dans la barre du bas. Les mesures où se trouvent ces notes se répètent.

**Autres façons :** maintenez **Alt** et cliquez ou faites glisser sur les mesures de la partition, ou réglez *Depuis la mesure* et *à* dans le panneau de gauche ; puis appuyez sur **Boucle**, ou cochez **Répéter des mesures**. Sans note sélectionnée, Boucle répète les mesures choisies de cette façon (mesures 1 à 4 si aucune ne l'a jamais été).

Les mesures répétées sont ombrées sur la partition, et la lecture revient à leur début chaque fois qu'elle atteint leur fin, en lecture simple aussi.

Cochez **Commencer plus lentement, puis accélérer** pour *Commencer à* un pourcentage du tempo écrit et aller *Plus vite de* un pas *à chaque fois*, jusqu'à 100 %. Le réglage Tempo s'applique de nouveau quand la boucle est désactivée.

En **Attendez-moi**, la musique attend aux notes de la boucle à chaque passage. En **Garder le tempo**, chaque passage est jugé à part, et les marques montrent le passage en cours. Seules les notes à l'intérieur de la boucle comptent dans le résultat.

## Ce que la partition montre pendant que vous jouez

Sous **Sur la partition**, trois interrupteurs, chacun indépendant et mémorisé :

- **Afficher ce que j'ai joué, en ombre** entoure de bleu chaque note que vous jouez, à la hauteur et au moment où vous l'avez jouée, avec sous elle une fine barre bleue aussi longue que vous avez tenu la touche. Une note jouée juste est entourée autour de la tête écrite, pour que vous la voyiez aussi ; les notes en avance, en retard et fausses se détachent à part. Les touches enfoncées pendant un décompte ne laissent pas d'ombre.
- **Faire pulser la note actuelle** fait gonfler puis rétrécir une fois la note au curseur. En Attendez-moi, l'accord que la musique attend respire jusqu'à ce que vous le jouiez.
- **Afficher la durée des notes sous forme de barres** dessine après chaque note une barre aussi longue que la note dure, comme un piano roll, colorée selon la façon dont vous l'avez jouée.

## Comme un jeu de rythme

Pour l'impression d'un jeu de rythme, choisissez **Suivre** dans l'onglet Affichage du ruban (ou *Affichage ▸ Suivre le curseur sur une ligne*) : la pièce devient une ligne sans fin au milieu de la vue, la clé, la tonalité et le chiffrage de mesure restent fixes à gauche, et les mesures glissent vers un curseur qui reste immobile. Avec le curseur **Point rebondissant** (*Options ▸ Exercice ▸ Style du curseur*), une balle atterrit sur chaque note au moment voulu. Le style du curseur (une barre, un point, le point rebondissant ou un émoji) s'applique dès qu'il est choisi, aussi bien quand la partition joue que quand vous vous exercez.

*Options ▸ Exercice* choisit aussi les **effets**. Sur la note jouée, **Faire battre la tête de chaque note jouée** fait gonfler sa tête une fois, et **Faire grandir et trembler toute la note que vous jouez** secoue la note entière ; le battement de la note au curseur, pendant qu'elle attend, est un interrupteur à part, ci-dessus : **Faire battre la note au niveau du curseur**. Les autres jaillissent de chaque note réussie : un anneau de halo en expansion, une aura lumineuse, des étincelles volantes, des étoiles scintillantes, des cœurs flottants ou un **feu d'artifice** (des étincelles qui montent, décrivent un arc et retombent), seuls ou ensemble. Le halo et l'aura disent comment la note s'est passée : vert quand elle était juste et à temps, orange quand elle était juste mais en avance ou en retard. Les étincelles, étoiles, cœurs et feux d'artifice brillent de toutes les couleurs. Une note fausse ou manquée ne jaillit pas, et sa couleur sur la partition dit ce qui s'est passé.

## Enregistrer une séance et la revoir

Cochez **Enregistrer cette séance** au-dessus de *Commencer l'exercice*, puis exercez-vous comme d'habitude. Quand la séance se termine, elle est sauvegardée, si vous avez joué quelque chose. Recommencer une séance jette l'enregistrement inachevé. Un enregistrement cesse de grandir après 30 minutes.

**Enregistrements…** ouvre les séances sauvegardées :

- Choisissez-en une à gauche. **Renommer…** lui donne un nom ; **Supprimer** la retire de l'ordinateur.
- **Lecture** déroule la partition comme elle s'est déroulée : le curseur, la couleur de chaque note telle qu'elle a été jugée, les notes jouées en ombre, et les effets choisis. Faites glisser le curseur de position vers n'importe quel moment.
- La liste sous la partition contient chaque note en avance, en retard, fausse ou manquée, avec son temps et sa mesure. Cliquez sur l'une d'elles pour aller une seconde avant.
- Vous entendez les autres portées et le métronome comme ils ont sonné. Avec le microphone, vous entendez votre propre enregistrement ; avec un clavier, les notes que vous avez jouées, dans le son du programme.
- **Exporter l'audio…** écrit ce mélange en WAV ou MP3. **Exporter la vidéo…** écrit un MP4 de la partition qui défile, avec le son. Il faut que [ffmpeg](https://ffmpeg.org/) soit installé et dans votre PATH ; Euterpes ne le télécharge jamais, et le bouton reste grisé sans lui.

Chaque enregistrement est un dossier dans `Documents\Euterpes\Recordings\<piece>`, contenant `take.json` (le texte de la partition tel qu'il était, les notes, les marques) et, avec le microphone, `microphone.wav`.

## À travailler ensuite

Chaque séance terminée enrichit un petit historique des endroits où des notes ont été ratées. Le panneau en tire jusqu'à trois suggestions : une main et des mesures qui continuent de poser problème (avec un bouton **Répéter ces mesures**), une partie qui pose problème bien plus souvent que les autres (travaillez-la d'abord seule), une habitude de jouer en avance ou en retard (travaillez avec le métronome), ou un type de note qui pose plus de problèmes que les autres : sauts d'une sixte ou plus, notes avec altérations, rythmes pointés ou syncopés, passages rapides, notes sur lignes supplémentaires, accords, ou une armure.

Les notes en avance ou en retard ne comptent pas comme erreurs : seules les notes fausses et manquées le font. Elles sont comptées séparément afin de déterminer si vous avez tendance à précipiter ou à ralentir (au moins 5 notes en avance ou en retard, soit un quart des notes jouées). Une fausse note isolée ne constitue pas une tendance : une catégorie nécessite au moins 8 essais et 3 erreurs, et une mesure doit avoir posé problème pendant deux séances. Tant qu'il n'y en a pas assez, le panneau affiche « Continuez à vous exercer et des suggestions apparaîtront ici. »

Seuls des compteurs sont conservés : jamais les notes que vous avez jouées ni le nom de la pièce (une pièce est distinguée par une empreinte de ses notes). Les anciens compteurs s'estompent, et 200 pièces au plus sont mémorisées. Les compteurs sont dans `practice-progress.json`, dans le dossier de données local. **Oublier mon historique** supprime le fichier.
