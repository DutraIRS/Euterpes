# Questions fréquentes

### Euterpes est-il gratuit ?

Oui. Il est gratuit et libre, placé dans le domaine public sous [l'Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Vous pouvez le soutenir avec **Faire un don** (Ko-fi) dans le programme ou sur le [site web](https://dutrairs.github.io/Euterpes/).

### Est-il prêt pour un usage quotidien ?

Oui. Euterpes est stable depuis la 1.0 et ses tests sont approfondis. L'application Android est encore une alpha. Gardez une copie des partitions qui comptent pour vous.

### Fonctionne-t-il sur Android ?

Oui, en alpha, sur tablettes et téléphones : le même éditeur, la lecture (dans une soundfont aussi), l'exercice, l'enregistrement en notation, l'importation et la numérisation d'une page avec l'appareil photo, l'accordeur, le métronome et la bibliothèque, disposés pour le tactile. Numériser a besoin des modèles de lecture, qui arrivent avec l'application depuis Google Play. Le jeu de rythme et le déchiffrage existent aussi dans l'application, sous forme d'onglets de la page Exercice ; la dictée n'existe que sur ordinateur. Voyez [Euterpes sur Android](android.md), qui explique aussi comment construire l'application.

### Faut-il une connexion Internet ?

Non. Tout fonctionne hors ligne. Sa seule requête propre est une petite vérification de mise à jour au démarrage, que vous pouvez désactiver. Voyez [Confidentialité](privacy.md).

### Prend-il en charge tous les fichiers LilyPond ?

Non. Euterpes lit la partie courante de LilyPond. Tout le reste est conservé dans le texte, jamais supprimé, et signalé comme problème. Voyez [Texte de partition](score-text.md).

### Dois-je installer LilyPond ?

Non. Euterpes dessine, joue, exporte et modifie les partitions sans lui. LilyPond est facultatif, pour des PDF, PNG et SVG de qualité imprimerie et un aperçu avant impression. Voyez [Gravure avec LilyPond](lilypond.md).

### Pourquoi la lecture est-elle silencieuse ?

Vérifiez que Windows a un périphérique de sortie actif, qu'Euterpes n'est pas coupé dans le mélangeur de volume et que l'interrupteur de **son** de la barre du bas n'est pas sur muet (**Ctrl+Maj+K** le bascule).

### La partition ne suit pas ma saisie

Elle suit un instant après que vous avez cessé de taper. Si une ligne est soulignée, le texte a un problème ; laissez la souris dessus.

### Puis-je importer un scan, un fichier MIDI ou MusicXML ?

Oui : *Fichier ▸ Importer…*, ou déposez le fichier sur la fenêtre. MusicXML, MEI, ABC, MIDI et LaTeX sont lus directement. Les scans et les images (PDF, PNG, JPG, TIFF, SVG) sont lus par [homr](https://github.com/liebharc/homr), fourni avec Euterpes, et un enregistrement d'une seule voix (WAV, MP3, FLAC, Ogg) est transcrit à l'oreille. Les deux sont expérimentaux : vérifiez donc le résultat. Sur Android, Importer lit les mêmes fichiers, sauf qu'une page numérisée doit être une image PNG ou JPEG, et *Numériser* en photographie une avec l'appareil photo. Voyez [Import et export](import-export.md).

### Puis-je jouer un morceau et obtenir la partition ?

Oui, avec un clavier MIDI, les touches à l'écran ou un microphone : *Fichier ▸ Enregistrer depuis le clavier ou le microphone…*, ou **Enregistrer** dans le ruban. Sur Android, **Enregistrer** se trouve sur la page Écrire (dans le menu ⋮ sur un téléphone). Voyez [Enregistrer en notation](recording.md).

### Puis-je m'exercer avec un microphone ou un clavier MIDI ?

Oui. Sur la page Exercice, choisissez sous *Entrée* un clavier MIDI ou le microphone (une voix à la fois). Si des notes jouées à temps comptent comme en retard, mesurez le délai d'entrée. Voyez [S'exercer](practice.md).

### Puis-je utiliser mes propres sons d'instruments ?

Oui : *Options ▸ Son* télécharge l'une des soundfonts gratuites qu'il propose, ou ajoute n'importe quel fichier SoundFont 2 (`.sf2`) que vous avez, sur ordinateur comme sur Android. Voyez [Vos propres soundfonts](soundfonts.md).

### Mon microphone est-il enregistré ?

Pas si vous ne le demandez pas. Le microphone ne s'ouvre que pendant que l'accordeur, l'exercice ou l'enregistrement écoute. Le son est analysé à son arrivée et jamais envoyé. Il n'est conservé que dans un seul cas : vous cochez **Enregistrer cette séance** sur la page Exercice et jouez avec le microphone ; l'enregistrement reste alors sur votre ordinateur jusqu'à ce que vous le supprimiez. Voyez [Confidentialité](privacy.md#le-microphone).

### Euterpes vérifie-t-il les mises à jour ?

Oui, une fois au démarrage : une requête pour un petit fichier du site du projet, sans rien sur vous ni vos partitions. Une version plus récente produit un avis, une fois. Désactivez la vérification avec *Aide ▸ Rechercher des mises à jour au démarrage*.

### Comment le désinstaller, et que deviennent mes fichiers ?

Utilisez *Paramètres ▸ Applications*. Le désinstallateur demande s'il faut supprimer votre bibliothèque et toutes les données d'Euterpes ; par défaut, elles sont conservées. Les partitions sauvegardées ailleurs sont toujours conservées. Voyez [Premiers pas](getting-started.md#désinstaller).

### Quelles langues parle-t-il ?

L'interface et la documentation sont disponibles en arabe, allemand, anglais, espagnol, français, italien, japonais, coréen, portugais du Brésil, russe et chinois simplifié. L'application suit la langue du système et permet d'en choisir une autre dans les *Options*.

### Puis-je agrandir le programme, ou le garder immobile ?

Oui, sur ordinateur : *Options ▸ Accessibilité* règle la **Taille du programme** (de 100 % à 200 %, à partir du prochain lancement). **Mouvement calme** arrête les battements, les éclats et les autres mouvements, et **Couleurs du verdict** permet de se passer du rouge et du vert dans l'exercice. Voyez [Options](options.md#accessibility).

### Où signaler un défaut ?

*Aide ▸ Signaler un problème…* ouvre le formulaire du [suivi d'incidents GitHub](https://github.com/DutraIRS/Euterpes/issues), et *Aide ▸ Ouvrir le dossier des journaux* montre le journal du programme, conservé uniquement sur votre ordinateur. Si une fenêtre d'erreur apparaît, **Signaler sur GitHub…** copie un rapport à coller dans l'incident. Indiquez les étapes pour reproduire et, si possible, une petite partition.
