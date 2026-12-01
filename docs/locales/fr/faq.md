# Questions fréquentes

### Euterpes est-il gratuit ?

Oui. Il est gratuit et libre, placé dans le domaine public sous [l'Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Vous pouvez le soutenir avec **Donate** (Ko-fi) dans le programme ou sur le [site web](https://dutrairs.github.io/Euterpes/).

### Est-il prêt pour un usage quotidien ?

C'est un logiciel pré-alpha. Il fonctionne et ses tests sont approfondis, mais il n'y a pas encore de version stable. Gardez une copie des partitions qui comptent.

### Faut-il internet ?

Non. Tout fonctionne hors ligne. Sa seule requête propre est une petite vérification de mise à jour au démarrage, que vous pouvez désactiver. Voyez [Confidentialité](privacy.md).

### Prend-il en charge tous les fichiers LilyPond ?

Non. Euterpes lit la partie courante de LilyPond. Tout le reste est conservé dans le texte, jamais supprimé, et signalé comme problème. Voyez [Texte de la partition](score-text.md).

### Dois-je installer LilyPond ?

Non. Euterpes dessine, joue, exporte et modifie les partitions sans lui. LilyPond est facultatif, pour des PDF, PNG et SVG de qualité imprimerie et un aperçu avant impression. Voyez [Gravure avec LilyPond](lilypond.md).

### Pourquoi la lecture est-elle silencieuse ?

Vérifiez que Windows a un périphérique de sortie actif, qu'Euterpes n'est pas coupé dans le mélangeur de volume et que l'interrupteur de **son** de la barre du bas n'est pas sur muet (**Ctrl+Maj+M** le bascule).

### La partition ne suit pas ma saisie

Elle suit un instant après que vous avez cessé de taper. Si une ligne est soulignée, le texte a un problème ; laissez la souris dessus.

### Puis-je importer un scan, un fichier MIDI ou MusicXML ?

Oui : *File ▸ Import…*. MusicXML, MIDI et LaTeX sont lus directement. Les scans (PDF, PNG, JPG, TIFF) demandent le programme gratuit [Audiveris](https://audiveris.github.io/audiveris/), qu'Euterpes n'installe pas. Voyez [Import et export](import-export.md).

### Puis-je jouer un morceau et obtenir la partition ?

Oui, avec un clavier MIDI, les touches à l'écran ou un microphone : *File ▸ Record from keyboard or microphone…*. Voyez [Enregistrer en notation](recording.md).

### Puis-je m'exercer avec un microphone ou un clavier MIDI ?

Oui. Sur la page Practice, choisissez sous *You play on* un clavier MIDI ou le microphone (une voix à la fois). Si des notes jouées à temps comptent comme en retard, mesurez le retard d'entrée. Voyez [S'exercer](practice.md).

### Puis-je utiliser mes propres sons d'instruments ?

Oui : *Options ▸ Sound* ajoute un fichier SoundFont 2 (`.sf2`). Voyez [Lecture et métronome](playback.md).

### Mon microphone est-il enregistré ?

Non. Le microphone ne s'ouvre que pendant que l'accordeur, l'exercice ou l'enregistrement écoute. Le son est analysé à son arrivée et jamais stocké ni envoyé. Voyez [Confidentialité](privacy.md).

### Euterpes vérifie-t-il les mises à jour ?

Oui, une fois au démarrage : une requête pour un petit fichier du site du projet, sans rien sur vous ni vos partitions. Une version plus récente produit un avis, une fois. Désactivez-le avec *Help ▸ Check for updates at startup*.

### Comment le désinstaller, et que deviennent mes fichiers ?

Utilisez *Paramètres ▸ Applications*. Le désinstallateur demande s'il faut supprimer votre bibliothèque et toutes les données d'Euterpes ; par défaut, elles sont conservées. Les partitions enregistrées ailleurs sont toujours conservées. Voyez [Premiers pas](getting-started.md).

### Quelles langues parle-t-il ?

L'interface et la documentation sont disponibles en arabe, allemand, anglais, espagnol, français, italien, japonais, coréen, portugais du Brésil, russe et chinois simplifié. L'application suit la langue du système et permet d'en choisir une autre dans les *Options*.

### Où signaler un défaut ?

Dans le [suivi d'incidents GitHub](https://github.com/DutraIRS/Euterpes/issues). Si une fenêtre d'erreur apparaît, **Report on GitHub…** copie un rapport à coller dans l'incident. Indiquez les étapes pour reproduire et, si possible, une petite partition.
