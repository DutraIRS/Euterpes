# S'exercer

Ouvrez **Exercice** (**Ctrl+2**). Euterpes joue le reste de la musique pendant que vous jouez votre partie, puis donne le bilan.

![La page Exercice](../../../website/assets/screenshots/practice-light.png)

## Organisation

L'onglet **Exercice** du ruban (visible sur cette seule page, à côté d'Affichage) contient **Votre partie**, **La musique**, **Vous jouez avec** et **Sur la partition**. Le panneau gauche, à l'emplacement du texte de la page Écrire, contient **Boucle**, **Commencer l'exercice**, **Bilan** et **À travailler ensuite**. Son onglet le replie, le séparateur règle sa largeur, et ces choix sont mémorisés.

## Démarrer une séance

1. **Votre partie.** Choisissez la portée jouée : *Main droite*, *Main gauche*, une portée par le nom de son instrument (*Flûte*, *Cor en fa*), ou par son numéro et sa clé si elle n'en a pas. Une voix à la fois.
2. **La musique.** Choisissez son comportement :
   - **Attendez-moi** s'arrête à chaque note jusqu'à ce qu'elle soit jouée. Les touches frappées avant que la musique n'atteigne une note ne comptent pas pour celle-ci, qu'elles soient justes ou fausses : la musique attend à chaque note, quel que soit le nombre de touches jouées en avance.
   - **Garder le tempo** poursuit au tempo de la barre inférieure. Chaque note est jugée *juste*, *en avance*, *en retard*, *incorrecte* ou *manquée*.
3. **Vous jouez avec.** Choisissez les touches à l'écran et du clavier, un clavier MIDI (*MIDI : nom* ; **Rechercher de nouveau les claviers MIDI** actualise la liste) ou *Microphone (une voix)*.
4. Appuyez sur **Commencer l'exercice**, ou Lecture (**Ctrl+Espace**). Arrêter (**Ctrl+.**) termine aussi le métronome. **Recommencer** près d'Arrêter (**Ctrl+R**) repart du début de la séance ou de la boucle, avec les marques effacées ; une séance interrompue n'entre pas dans l'historique.

Le curseur se place sur la première note. En Garder le tempo, les notes sont marquées pendant le jeu ; à l'arrêt, le résumé donne le nombre de notes attendues trouvées et leur part jouée à temps.

Le groupe **Vous jouez avec** permet aussi de **Faire entendre ma partie**, de **Jouer les notes saisies** (activé par défaut) et d'**Accepter la bonne note dans toute octave**, utile au microphone ou pour une voix distante d'une octave.

### Touches à l'écran

Avec *Touches à l'écran et du clavier*, un piano apparaît. **A W S E D F T G Y H U J** jouent une octave depuis Do, **K O L P ; '** la prolongent, et **Z** / **X** changent d'octave. Voir [Raccourcis clavier](keyboard-shortcuts.md#le-clavier-à-lécran).

### Microphone

Le microphone suit une voix à la fois, ne s'ouvre que pendant l'exercice ou l'accordeur, et ne conserve rien. Son bouton de la barre inférieure le coupe pour tout le programme. Voir [Confidentialité](privacy.md).

## Délai d'entrée

Chaque note arrive au programme avec quelques millisecondes de retard, variable selon l'entrée.

1. Appuyez sur le bouton Métronome près de la liste des entrées.
2. Tapez une note ou une touche en rythme avec les clics.
3. La distance médiane entre clic et frappe devient le délai d'entrée.

Le message doit indiquer « Délai d'entrée : n ms. Il est réglé pour l'exercice. » Ce délai se règle aussi dans *Options ▸ Délai d'entrée pendant l'exercice* (0 à 400 ms). Augmentez-le si les notes jouées à temps sont comptées en retard.

## Boucle

Sélectionnez les notes difficiles, puis appuyez sur **Boucle** dans la barre inférieure : leurs mesures se répètent. Autres méthodes : maintenir **Alt** et cliquer ou faire glisser sur la partition, ou saisir *Depuis la mesure* et *à* dans le panneau, puis choisir **Boucle** ou **Répéter des mesures**. Sans sélection préalable, ce sont les mesures ainsi choisies (1 à 4 par défaut) qui sont répétées.

Les mesures répétées sont ombrées et la lecture revient à leur début à la fin, même lors d'une lecture simple. Cochez **Commencer plus lentement, puis accélérer** pour partir d'un pourcentage du tempo écrit et gagner une valeur *à chaque passage*, jusqu'à 100 %. Le réglage Tempo reprend ses droits hors boucle.

En **Attendez-moi**, la musique attend les notes à chaque passage. En **Garder le tempo**, chaque passage est évalué séparément et seules les notes de la boucle comptent.

## Affichage pendant le jeu

Sous **Sur la partition** :

- **Afficher ce que j'ai joué, en ombre** entoure les notes jouées en bleu, à leur hauteur et moment, avec une barre correspondant à la durée tenue. Une note juste est autour de la tête écrite ; une note avancée, tardive ou fausse est séparée. Rien n'apparaît pendant le décompte.
- **Faire pulser la note actuelle** agrandit et réduit une fois la note du curseur. En Attendez-moi, l'accord attendu respire jusqu'à son exécution.
- **Afficher la durée des notes sous forme de barres** dessine après chaque note une barre à sa durée, comme un piano roll, colorée selon le résultat.

## Comme un jeu de rythme

Choisissez **Suivre** dans Affichage (ou *Affichage ▸ Suivre le curseur sur une ligne*) : la pièce devient une ligne sans fin, avec clé, tonalité et mesure fixes à gauche, tandis que les mesures défilent vers le curseur immobile. Avec le curseur **Point rebondissant** (*Options ▸ Exercice ▸ Style du curseur*), une balle atterrit sur chaque note à son moment. Le style s'applique pendant lecture et exercice.

*Options ▸ Exercice* règle aussi les **effets** : pulsation de la note, halo, aura, étincelles, étoiles, cœurs ou feux d'artifice, seuls ou combinés. Halo et aura indiquent le résultat : vert si juste et à temps, orange si juste mais tôt ou tard. Les autres effets prennent les couleurs choisies. Une note incorrecte ou manquée ne produit aucun effet.

## Enregistrer et revoir une séance

Cochez **Enregistrer cette séance** avant *Commencer l'exercice*. À la fin, elle est conservée si quelque chose a été joué ; recommencer supprime la prise interrompue. Un enregistrement s'arrête après 30 minutes.

**Enregistrements…** ouvre les séances :

- choisissez-en une à gauche ; **Renommer…** lui donne un nom et **Supprimer** la retire de l'ordinateur ;
- **Lecture** rejoue le déroulement : curseur, résultats, ombres et effets ; le curseur temporel permet de se déplacer ;
- la liste sous la partition contient notes avancées, tardives, fausses ou manquées, avec temps et mesure ; un clic s'y rend une seconde auparavant ;
- les autres portées et le métronome sont entendus ; avec le microphone, votre enregistrement est rejoué, avec un clavier, les notes sont synthétisées ;
- **Exporter l'audio…** écrit le mélange en WAV ou MP3 ; **Exporter la vidéo…** écrit un MP4. La vidéo exige [ffmpeg](https://ffmpeg.org/) dans le PATH ; Euterpes ne le télécharge pas.

Chaque enregistrement est un dossier dans `Documents\Euterpes\Recordings\<piece>`, contenant `take.json` (texte, notes et marques) et, au microphone, `microphone.wav`.

## À travailler ensuite

Chaque séance terminée alimente un petit historique des erreurs. Le panneau propose jusqu'à trois pistes : une main et des mesures problématiques, avec **Répéter ces mesures** ; une partie beaucoup plus souvent fautive que les autres (travaillez-la d'abord seule) ; une tendance à jouer en avance ou en retard (travaillez avec le métronome) ; ou une catégorie récurrente : grands intervalles, altérations, rythmes pointés ou syncopés, passages rapides, lignes supplémentaires, accords ou armures.

Les notes en avance ou en retard ne comptent pas comme erreurs : seules les notes incorrectes et manquées le font. Elles sont comptées séparément afin de déterminer si vous avez tendance à précipiter ou à ralentir (au moins 5 notes en avance ou en retard, soit un quart des notes jouées). Une fausse note isolée ne constitue pas une tendance : une catégorie nécessite au moins 8 essais et 3 erreurs, et une mesure doit avoir posé problème pendant deux séances. Sinon apparaît « Continuez à vous exercer… ».

Seuls des compteurs sont conservés, jamais les notes jouées ni le nom de la pièce (identifiée par une empreinte de ses notes). Les anciens compteurs s'effacent ; 200 pièces au plus sont mémorisées. Ils résident dans `practice-progress.json` des données locales ; **Oublier mon historique** supprime ce fichier.
