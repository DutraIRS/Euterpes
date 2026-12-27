# S'exercer

Ouvrez **Exercice** (**Ctrl+2**). Euterpes joue le reste de la musique pendant que vous jouez votre partie, puis donne le bilan.

![La page Exercice](../../../website/assets/screenshots/practice-light.png)

## Organisation

L'onglet **Exercice** du ruban (visible sur cette seule page, à côté d'Affichage) commence par ce dont chaque séance a besoin : **Commencer l'exercice** et **Recommencer**, votre **Partie** et le **Tempo**. Ce qui se règle une fois pour toutes est derrière le bouton **Réglages**, qui indique sur quoi vous jouez vos notes : appuyez dessus pour afficher ou replier **Entrée** et **Sur la partition**. À côté de cet onglet se trouvent trois exercices, chacun dans son propre onglet avec sa propre portée : le [jeu de rythme](#jeu-de-rythme), le [déchiffrage](#déchiffrage) et la [dictée](#dictée). Aucun ne touche à la pièce ouverte, et les choix de chacun sont mémorisés. Dans l'[application Android](android.md), les trois sont des onglets de la page Exercice. Le panneau de gauche, à l'emplacement du texte sur la page Écrire, contient **Bilan**, la **Boucle**, **Enregistrement** et, tout en bas, **À travailler ensuite**. Son onglet sur le séparateur le replie et le ramène, et faire glisser le séparateur règle sa largeur ; les deux sont mémorisés.

## Démarrer une séance

1. **Partie.** Choisissez la portée jouée : *Main droite*, *Main gauche*, une portée par le nom de son instrument (*Flûte*, *Cor en fa*), ou par son numéro et sa clé si elle n'en a pas. Cochez-en plusieurs pour les jouer ensemble, comme les deux mains.
2. **Tempo.** Choisissez le comportement de la musique :
   - **Attendez-moi** s'arrête à chaque note jusqu'à ce qu'elle soit jouée. Les touches frappées avant que la musique n'atteigne une note ne comptent pas pour celle-ci, qu'elles soient justes ou fausses : la musique attend à chaque note, quel que soit le nombre de touches jouées en avance.
   - **Garder le tempo** continue au tempo réglé dans la barre du bas. Chaque note est jugée *juste*, *en avance*, *en retard*, *fausse* ou *manquée*. Une mauvaise touche jouée là où une note était attendue est une seule erreur : elle compte comme fausse, pas aussi comme manquée.
3. **Entrée**, derrière **Réglages**. Choisissez *Touches à l'écran et du clavier*, un clavier MIDI (listé comme *MIDI : nom* ; **Rechercher de nouveau les claviers MIDI** actualise la liste) ou *Microphone (une voix)*.
4. Appuyez sur **Commencer l'exercice**, ou sur Lecture dans la barre du bas (**Espace** sur la partition, **Ctrl+Espace** partout) : sur la page Exercice, cela démarre une séance. Arrêter (**Ctrl+.**) la termine, et le métronome avec elle. **Recommencer**, à côté de *Commencer l'exercice* (**Ctrl+R**), reprend la séance depuis le début, ou depuis le début de la boucle, avec les marques effacées ; la séance inachevée n'est pas comptée dans votre historique.

**Vous devriez voir** le curseur aller sur votre première note. En Garder le tempo, chaque note est marquée sur la partition pendant que vous jouez, et quand vous arrêtez, un résumé indique combien de notes attendues vous avez trouvées et quelle part était à temps.

Aussi dans le groupe **Entrée** :

- **Faire entendre aussi ma partie** joue votre partie avec le reste.
- **Faire entendre les notes que je joue** fait sonner les notes que vous jouez (activé par défaut).
- **Toutes les octaves sont acceptées** accepte la bonne note dans n'importe quelle octave. Utile avec le microphone, ou pour une voix à une octave de distance.

### Durée de tenue de chaque note

En Garder le tempo, ainsi que dans le jeu de rythme et le déchiffrage, une note est aussi jugée à sa fin : relâchée bien avant sa fin, elle est *trop courte* ; tenue bien au-delà, jusque dans la note suivante ou un silence, elle est *tenue trop longtemps*. Chacune est une seconde marque sur une note déjà trouvée, de la couleur des notes en avance et en retard, et comptée sous le résumé seulement s'il y en a une. Une note tenue trop peu ou trop longtemps compte pour la moitié d'une note juste dans le grand chiffre, et une séance n'est parfaite que si chaque note est tenue sur toute sa durée.

Les touches et un clavier MIDI indiquent toujours quand une note est relâchée, et la pédale forte d'un clavier MIDI compte : une touche relâchée pendant que la pédale est enfoncée est tenue jusqu'à ce que la pédale remonte. Le microphone n'entend la fin d'une note que sur un instrument qui tient son son, comme une flûte, un violon ou une voix. Un piano ou une guitare s'éteint de lui-même, donc avec le microphone leurs durées ne sont pas jugées, pas plus que les notes des jeux, qui ne désignent aucun instrument.

### Touches à l'écran

Avec *Touches à l'écran et du clavier*, un piano apparaît, avec ses 88 touches, de A0 à C8. Dans une fenêtre basse, il est replié à l'ouverture de la page ; sa languette le relève. Cliquez dessus, ou jouez avec les touches de l'ordinateur : **A W S E D F T G Y H U J** forment une octave depuis Do, **K O L P ; '** la prolongent, **Z** et **X** descendent et montent d'une octave. Voir [Raccourcis clavier](keyboard-shortcuts.md#le-clavier-à-lécran).

### Microphone

Le microphone suit une voix à la fois. Il ne s'ouvre que pendant que l'exercice (ou l'accordeur) écoute, et ce qu'il entend n'est jamais conservé. Le bouton du microphone dans la barre du bas le coupe pour tout le programme. Voir [Confidentialité](privacy.md).

## Délai d'entrée

Chaque note arrive au programme avec quelques millisecondes de retard, variable selon l'entrée.

1. Appuyez sur **Calibrer** près de la liste des entrées.
2. Tapez une note ou une touche en rythme avec les clics.
3. La distance médiane entre clic et frappe devient le délai d'entrée.

**Vous devriez voir** « Délai d'entrée : n ms. Il est réglé pour l'exercice. » Vous pouvez aussi le régler à la main dans *Options ▸ Exercice ▸ Délai d'entrée pendant l'exercice* (0 à 400 ms). Augmentez-le si les notes jouées à temps sont comptées en retard.

## Boucle

Répétez les mesures que vous trouvez difficiles.

**Le plus rapide :** sélectionnez les notes (cliquez sur l'une, Maj+clic sur une autre), puis appuyez sur le bouton **Boucle** dans la barre du bas. Les mesures où se trouvent ces notes se répètent. Le bouton les nomme, sur toutes les pages, et un clic dessus met fin à la boucle.

**Autres façons :** faites un clic droit sur une mesure et choisissez *Boucler à partir d'ici* ou *Boucler jusqu'ici*. Ou maintenez **Alt** et cliquez ou faites glisser sur les mesures de la partition, ou réglez *Depuis la mesure* et *à* dans le panneau de gauche ; puis appuyez sur **Boucle**, ou cochez **Répéter des mesures**. Sans note sélectionnée, Boucle répète les mesures choisies de cette façon (mesures 1 à 4 si aucune ne l'a jamais été).

Les mesures répétées sont ombrées sur la partition, et la lecture revient à leur début chaque fois qu'elle atteint leur fin, en lecture simple aussi.

Cochez **Commencer plus lentement, puis accélérer** pour *Commencer à* un pourcentage du tempo écrit et aller *Plus vite de* un pas *à chaque fois*, jusqu'à 100 %. Le réglage Tempo s'applique de nouveau quand la boucle est désactivée.

En **Attendez-moi**, la musique attend aux notes de la boucle à chaque passage. En **Garder le tempo**, chaque passage est jugé à part, et les marques montrent le passage en cours. Seules les notes à l'intérieur de la boucle comptent dans le résultat.

## Ce que la partition montre pendant que vous jouez

Sous **Sur la partition**, derrière **Réglages**, trois interrupteurs, chacun indépendant et mémorisé :

- **Afficher ce que j'ai joué, en ombre** entoure de bleu chaque note que vous jouez, à la hauteur et au moment où vous l'avez jouée, avec sous elle une fine barre bleue aussi longue que vous avez tenu la touche. Une note jouée juste est entourée autour de la tête écrite, pour que vous la voyiez aussi ; les notes en avance, en retard et fausses se détachent à part. Les touches enfoncées pendant un décompte ne laissent pas d'ombre.
- **Faire battre la note au niveau du curseur** la fait gonfler puis rétrécir une fois. En Attendez-moi, l'accord que la musique attend respire jusqu'à ce que vous le jouiez.
- **Afficher la durée des notes sous forme de barres** dessine après chaque note une barre aussi longue que la note dure, comme un piano roll, colorée selon la façon dont vous l'avez jouée.

## Comme un jeu de rythme

Pour l'impression d'un jeu de rythme, choisissez **Suivre** dans l'onglet Affichage du ruban (ou *Affichage ▸ Suivre le curseur sur une ligne*) : la pièce devient une ligne sans fin au milieu de la vue, la clé, la tonalité et le chiffrage de mesure restent fixes à gauche, et les mesures glissent vers un curseur qui reste immobile. Avec le curseur **Point rebondissant** (*Options ▸ Exercice ▸ Style du curseur*), une balle atterrit sur chaque note au moment voulu. Le style du curseur (une barre, un point, le point rebondissant ou un émoji) s'applique dès qu'il est choisi, aussi bien quand la partition joue que quand vous vous exercez.

*Options ▸ Exercice* choisit aussi les **effets**. Sur la note jouée, **Faire battre la tête de chaque note jouée** fait gonfler sa tête une fois, et **Faire grandir et trembler toute la note que vous jouez** secoue la note entière ; le battement de la note au curseur, pendant qu'elle attend, est un interrupteur à part, ci-dessus : **Faire battre la note au niveau du curseur**. Les autres jaillissent de chaque note réussie : un anneau de halo en expansion, une aura lumineuse, des étincelles volantes, des étoiles scintillantes, des cœurs flottants ou un **feu d'artifice** (des étincelles qui montent, décrivent un arc et retombent), seuls ou ensemble. Le halo et l'aura disent comment la note s'est passée : vert quand elle était juste et à temps, orange quand elle était juste mais en avance ou en retard (ou les couleurs choisies sous *Options ▸ Accessibilité ▸ Couleurs du verdict*). **Mouvement calme**, sur la même page Accessibilité, arrête tous ces mouvements d'un coup. Les étincelles, étoiles, cœurs et feux d'artifice prennent la palette choisie sous *Couleurs des effets* : toutes les couleurs, tant que vous n'en choisissez pas une autre. Une note fausse ou manquée ne jaillit pas, et sa couleur sur la partition dit ce qui s'est passé.

## Jeu de rythme

L'onglet **Rythme** affiche quelques mesures d'un rythme à jouer à temps. La musique est construite comme une phrase : une mesure revient, une autre lui répond, et la dernière mesure se clôt sur une note tenue.

1. Choisissez un **niveau** : le *1* comporte des noires et des blanches (en 3/4, la dernière mesure se termine sur une blanche pointée) ; le *2* ajoute les silences, les blanches pointées et les rondes ; le *3* ajoute les croches ; le *4* ajoute les notes pointées, les demi-soupirs et le 6/8 ; le *5* ajoute les doubles croches, les syncopes et le 5/4 ; le *6* ajoute les notes liées par-dessus la barre de mesure, le 9/8 et le 12/8. Choisissez le nombre de **Mesures** (de 1 à 8) et le **Tempo**, en battements par minute.
2. **Écouter**, ou Lecture dans la barre du bas, joue le rythme après une mesure de clics, pour que vous entendiez comment il va.
3. Appuyez sur **Démarrer**, ou sur Espace. Après une mesure de clics, jouez le rythme : appuyez sur n'importe quelle touche de l'ordinateur ou sur le bouton **Tapoter**, ou jouez n'importe quelle note sur l'entrée choisie dans l'onglet Exercice, un clavier MIDI ou le microphone. Tenez chaque note sur toute sa durée : une blanche se tient deux temps (voir [Durée de tenue de chaque note](#durée-de-tenue-de-chaque-note)). La hauteur ne compte jamais. **Clic sur chaque temps** fait continuer les clics pendant que vous jouez. **Arrêter**, ou Échap, met fin au passage.

**Vous devriez voir** chaque note colorée sur la portée à mesure qu'elle est jugée, comme en Garder le tempo : à temps, en avance, en retard ou manquée, avec la même tolérance et le même [délai d'entrée](#délai-dentrée). À la fin, un grand chiffre donne la part à temps, et une ligne en dessous compte chaque catégorie. Appuyez sur **Démarrer** pour réessayer les mêmes mesures, ou sur **Nouveau rythme** pour en avoir d'autres.

## Déchiffrage

L'onglet **Déchiffrage** affiche quelques mesures que vous n'avez jamais vues, à jouer une seule fois, à vue, à temps et à la hauteur écrite.

1. Choisissez un **niveau** (le même que celui de la dictée, ci-dessous), le nombre de **Mesures**, une clé et le **Tempo**. Chaque niveau commence à un tempo lent qui lui est propre.
2. Lisez les mesures. **Écouter**, ou Lecture dans la barre du bas, les joue, si vous voulez d'abord les entendre ; **Nouvelles mesures** en crée d'autres.
3. Appuyez sur **Démarrer**, ou sur Espace. Après une mesure de clics, jouez les mesures une fois sur l'entrée choisie dans l'onglet Exercice : un clavier MIDI, le microphone ou le piano à l'écran. **Arrêter**, ou Échap, met fin à la séance.

**Vous devriez voir** chaque note colorée à mesure qu'elle est jugée, la hauteur et le moment ensemble, comme dans une séance d'exercice, et à la fin la part de notes justes et une ligne qui compte chaque catégorie.

## Dictée

L'onglet **Dictée** joue une courte mélodie que vous devez écrire, sur une portée à elle dans l'onglet. Les outils d'écriture sont dans le ruban de l'onglet, et la pièce ouverte n'est jamais touchée.

1. Choisissez un **niveau** : le *1* avance par degrés conjoints en do, sol ou fa majeur, en noires et en blanches ; le *2* ajoute les tierces, les silences, ré et si bémol majeur ; le *3* ajoute les sauts jusqu'à la quinte et les croches ; le *4* ajoute les notes pointées, le 6/8 et les tonalités à trois dièses ou bémols ; le *5* ajoute les tonalités mineures, les liaisons de prolongation, l'articulation et les nuances ; le *6* ajoute les grands sauts, les doubles croches et les tonalités à quatre dièses ou bémols. Choisissez le nombre de **Mesures** et une clé. La tonalité et le chiffrage de mesure sont affichés au-dessus de la portée. Comme dans le jeu de rythme, une mesure revient, une autre lui répond, et la mélodie retrouve la tonique.
2. **Lecture** joue la mélodie après une mesure de clics. Écoutez-la aussi souvent que vous le voulez.
3. Écrivez ce que vous entendez sur la portée, qui porte déjà la clé, l'armure et le chiffrage de mesure de la mélodie : choisissez une valeur sous **Note** et cliquez sur la portée, comme sur la page Écrire, à ceci près qu'ici une note ne sonne pas quand on la place, avec à côté **Silences**, **Altérations**, **Articulations** et **Nuances**. La liaison de prolongation (‿) sous **Note** lie la note que vous cliquez à la suivante, pour une note tenue au-delà de la barre de mesure (niveau 5). Avec **Donner la première note**, la portée commence par la première note de la mélodie. **Annuler** (ou Ctrl+Z) revient sur la dernière modification, et **Effacer** permet de recommencer.
4. Appuyez sur **Vérifier**.

**Vous devriez voir** le total sur 100 et, en dessous, six rubriques, chacune notée à part :

- **Intervalles** (20) : les écarts d'une note à la suivante. Une mélodie écrite un ton trop haut a tous ses intervalles justes.
- **Hauteur** (20) : les notes elles-mêmes, à la bonne octave.
- **Rythme** (20) : où commence chaque note et combien de temps elle dure (une liaison de prolongation réunit ses notes).
- **Articulation** (15) : le staccato, les accents et les autres signes.
- **Nuances** (10) : la nuance de chaque note.
- **Silences et liaisons** (15) : les silences, leur place et leur durée, et les notes liées.

Là où la mélodie n'a aucun signe d'une catégorie, cette rubrique suit les notes que vous avez placées au bon moment, si bien qu'une portée vide ne rapporte rien. La mélodie apparaît ensuite sous votre réponse telle qu'elle a été écrite, chaque note en vert quand votre réponse l'a à la bonne hauteur et au bon moment, et en rouge sinon. **Lecture** joue toujours la mélodie, et **Lire la vôtre** joue votre réponse telle qu'elle est écrite, pour que vous entendiez où les deux se séparent. **Nouvelle mélodie** en crée une autre.

## Enregistrer une séance et la revoir

Cochez **Enregistrer cette séance** dans le panneau de gauche, puis exercez-vous comme d'habitude. Quand la séance se termine, elle est sauvegardée, si vous avez joué quelque chose. Recommencer une séance jette l'enregistrement inachevé. Un enregistrement cesse de grandir après 30 minutes.

**Enregistrements…** ouvre les séances sauvegardées :

- Choisissez-en une à gauche. **Renommer…** lui donne un nom ; **Supprimer** la retire de l'ordinateur.
- **Lecture** déroule la partition comme elle s'est déroulée : le curseur, la couleur de chaque note telle qu'elle a été jugée, les notes jouées en ombre, et les effets choisis. Faites glisser le curseur de position vers n'importe quel moment, ou cliquez sur la partition pour aller au moment où la séance y était.
- La liste sous la partition contient chaque note en avance, en retard, fausse ou manquée, avec son temps et sa mesure. Cliquez sur l'une d'elles pour aller une seconde avant.
- Vous entendez les autres portées et le métronome comme ils ont sonné. Avec le microphone, vous entendez votre propre enregistrement ; avec un clavier, les notes que vous avez jouées, dans le son du programme.
- **Exporter l'audio…** écrit ce mélange en WAV ou MP3. **Exporter la vidéo…** écrit un MP4 de la partition qui défile, avec le son. Il faut que [ffmpeg](https://ffmpeg.org/) soit installé et dans votre PATH ; Euterpes ne le télécharge jamais, et le bouton reste grisé sans lui.

Chaque enregistrement est un dossier dans `Documents\Euterpes\Recordings\<piece>`, contenant `take.json` (le texte de la partition tel qu'il était, les notes, les marques) et, avec le microphone, `microphone.wav`.

## À travailler ensuite

Chaque séance terminée enrichit un petit historique des endroits où des notes ont été ratées. Le panneau en tire jusqu'à trois suggestions : une main et des mesures qui continuent de poser problème (avec un bouton **Répéter ces mesures**), une partie qui pose problème bien plus souvent que les autres (travaillez-la d'abord seule), une habitude de jouer en avance ou en retard (travaillez avec le métronome), ou un type de note qui pose plus de problèmes que les autres : sauts d'une sixte ou plus, notes avec altérations, rythmes pointés ou syncopés, passages rapides, notes sur lignes supplémentaires, accords, ou une armure.

Les notes en avance ou en retard ne comptent pas comme erreurs : seules les notes fausses et manquées le font. Elles sont comptées séparément afin de déterminer si vous avez tendance à précipiter ou à ralentir (au moins 5 notes en avance ou en retard, soit un quart des notes jouées). Une fausse note isolée ne constitue pas une tendance : une catégorie nécessite au moins 8 essais et 3 erreurs, et une mesure doit avoir posé problème pendant deux séances. Tant qu'il n'y en a pas assez, le panneau affiche « Continuez à vous exercer et des suggestions apparaîtront ici. »

Seuls des compteurs sont conservés : jamais les notes que vous avez jouées ni le nom de la pièce (une pièce est distinguée par une empreinte de ses notes). Les anciens compteurs s'estompent, et 200 pièces au plus sont mémorisées. Les compteurs sont dans `practice-progress.json`, dans le dossier de données local. **Oublier mon historique** supprime le fichier.
