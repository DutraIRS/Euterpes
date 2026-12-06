# Questions fréquentes

### Euterpes est-il gratuit ?

Oui. Il est gratuit et libre, placé dans le domaine public sous [l'Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Vous pouvez le soutenir avec **Faire un don** (Ko-fi) dans le programme ou sur le [site web](https://dutrairs.github.io/Euterpes/).

### Est-il prêt pour un usage quotidien ?

Oui. Euterpes 1.0 est la version stable et ses tests sont approfondis. Gardez une copie des partitions qui comptent pour vous.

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

Oui : *Fichier ▸ Importer…*. MusicXML, MIDI et LaTeX sont lus directement. Les scans (PDF, PNG, JPG, TIFF) sont lus par [homr](https://github.com/liebharc/homr), fourni avec Euterpes ; c'est expérimental, vérifiez donc le résultat par rapport à la page. Voyez [Import et export](import-export.md).

### Puis-je jouer un morceau et obtenir la partition ?

Oui, avec un clavier MIDI, les touches à l'écran ou un microphone : *Fichier ▸ Enregistrer depuis le clavier ou le microphone…*. Voyez [Enregistrer en notation](recording.md).

### Puis-je m'exercer avec un microphone ou un clavier MIDI ?

Oui. Sur la page Exercice, choisissez sous *Entrée* un clavier MIDI ou le microphone (une voix à la fois). Si des notes jouées à temps comptent comme en retard, mesurez le délai d'entrée. Voyez [S'exercer](practice.md).

### Puis-je utiliser mes propres sons d'instruments ?

Oui : *Options ▸ Son* ajoute un fichier SoundFont 2 (`.sf2`). Voyez [Lecture et métronome](playback.md#votre-propre-soundfont).

### Mon microphone est-il enregistré ?

Non. Le microphone ne s'ouvre que pendant que l'accordeur, l'exercice ou l'enregistrement écoute. Le son est analysé à son arrivée et jamais stocké ni envoyé. Voyez [Confidentialité](privacy.md#le-microphone).

### Euterpes vérifie-t-il les mises à jour ?

Oui, une fois au démarrage : une requête pour un petit fichier du site du projet, sans rien sur vous ni vos partitions. Une version plus récente produit un avis, une fois. Désactivez la vérification avec *Aide ▸ Rechercher des mises à jour au démarrage*.

### Comment le désinstaller, et que deviennent mes fichiers ?

Utilisez *Paramètres ▸ Applications*. Le désinstallateur demande s'il faut supprimer votre bibliothèque et toutes les données d'Euterpes ; par défaut, elles sont conservées. Les partitions sauvegardées ailleurs sont toujours conservées. Voyez [Premiers pas](getting-started.md#désinstaller).

### Quelles langues parle-t-il ?

L'interface et la documentation sont disponibles en arabe, allemand, anglais, espagnol, français, italien, japonais, coréen, portugais du Brésil, russe et chinois simplifié. L'application suit la langue du système et permet d'en choisir une autre dans les *Options*.

### Où signaler un défaut ?

*Aide ▸ Signaler un problème…* ouvre le formulaire du [suivi d'incidents GitHub](https://github.com/DutraIRS/Euterpes/issues), et *Aide ▸ Ouvrir le dossier des journaux* montre le journal du programme, conservé uniquement sur votre ordinateur. Si une fenêtre d'erreur apparaît, **Signaler sur GitHub…** copie un rapport à coller dans l'incident. Indiquez les étapes pour reproduire et, si possible, une petite partition.
