# Premiers pas

## Configuration requise

- Windows 10 ou ultérieur, 64 bits, ou un bureau Linux 64 bits : testé sous Debian 13 ; Ubuntu 24.04 ou ultérieur et les autres distributions avec glibc 2.39 ou ultérieure devraient fonctionner.
- Un périphérique de sortie audio.
- Facultatif : un clavier MIDI ou un microphone, pour [s'exercer](practice.md) et [enregistrer](recording.md).
- Facultatif : [LilyPond](https://lilypond.org/) 2.24 ou ultérieur, pour une gravure de qualité imprimerie.

## Installer

1. Téléchargez **Euterpes-Setup.exe** depuis la [dernière version](https://github.com/DutraIRS/Euterpes/releases/latest) et lancez-le. Ou décompressez **Euterpes-Portable.zip** et lancez `Euterpes.exe`.
2. L'installateur demande quelle soundfont télécharger, s'il y en a une, et où conserver votre **bibliothèque** de pièces (*Documents\Euterpes\Library*, sauf si vous choisissez un autre dossier) ; voir [La bibliothèque](library.md#choose-where-it-lives). Une installation silencieuse accepte `/LIBRARY=<folder>` et `/SOUNDFONT=light|standard|best|none`.
3. L'installateur peut aussi créer une icône sur le bureau et associer les fichiers `.ly` à Euterpes, pour les ouvrir d'un double-clic. Euterpes garde une seule fenêtre : un fichier ouvert pendant qu'il tourne va dans cette fenêtre, qui propose d'abord de sauvegarder vos modifications et passe au premier plan.

Chaque paquet se trouve dans la [dernière version](https://github.com/DutraIRS/Euterpes/releases/latest), avec sa somme de contrôle SHA-256 dans `SHA256SUMS.txt` :

| Paquet | Pour | Comment |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 et 11, 64 bits | Lancez-le. Il pose les questions sur la soundfont et la bibliothèque, comme ci-dessus. |
| **Euterpes-Portable.zip** | Windows, sans installation | Décompressez-le n'importe où et lancez `Euterpes.exe`. Les réglages et les journaux vont dans `%LOCALAPPDATA%\Euterpes`, comme avec l'installateur, et il demande où conserver la bibliothèque la première fois. |
| **Microsoft Store** | Windows | Obtenez-le depuis le Store ; le Store le tient à jour. |
| **Euterpes-Linux-amd64.deb** | Debian et Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | Tout Linux 64 bits | Décompressez-le n'importe où et lancez `Euterpes/Euterpes`. |
| **Euterpes-Linux-x86_64.flatpak** | Tout Linux avec Flatpak | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, puis `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | Tout Linux avec snapd | `sudo snap install euterpes`, ou depuis [le Snap Store](https://snapcraft.io/euterpes) ; il le tient à jour. |

Le son nécessite PortAudio (`libportaudio2`), que le .deb installe ; pour une gravure de qualité imprimerie, `sudo apt install lilypond`. Le Flatpak peut lire votre dossier personnel et utilise les périphériques audio ; le snap demande la même chose par ses interfaces (plugs).

Euterpes n'exige ni compte ni connexion Internet.

## Le premier lancement

**Vous devriez voir** la page Écrire avec l'*Épitaphe de Seikilos* ouverte : le texte LilyPond à gauche, la portée à droite et la barre de lecture en bas.

Deux choses peuvent être proposées une seule fois :

- **Choisissez votre bibliothèque.** Choisissez un dossier pour votre [bibliothèque](library.md). Par défaut : *Documents\Euterpes\Library*. Dix pièces à essayer y sont placées. Après l'installateur Windows, qui l'a déjà demandé, cette étape est omise et la bibliothèque est aussitôt remplie.
- **Le voyage d'Orphée.** Une courte aventure qui enseigne le programme, une compétence à la fois. Choisissez *Commencer l'aventure* ou *Pas maintenant*. Elle vous attend dans le menu **Aide** quand vous le voulez.

## La fenêtre

Une barre à gauche choisit la page :

| Page | Raccourci | Pour |
|---|---|---|
| Écrire | Ctrl+1 | Le texte et la portée. |
| Exercice | Ctrl+2 | Jouer votre partie. |
| Accordeur | Ctrl+3 | Accorder un instrument. |
| Métronome | Ctrl+4 | Un clic avec un pendule oscillant. |
| Bibliothèque | Ctrl+5 | Vos pièces. |

Sous la barre : **Faire un don** (Euterpes est gratuit ; Faire un don ouvre Ko-fi) et **Options** (Ctrl+,).

La barre du bas contient Lecture, Arrêter, le tempo, un bouton vers le métronome, les interrupteurs du microphone et du son, et un compteur de problèmes du texte.

## Ouvrir une partition

Appuyez sur **Ctrl+O** et choisissez un fichier `.ly`. Vous pouvez aussi lancer Euterpes avec un fichier : `Euterpes.exe piece.ly`, ou faire glisser un fichier depuis l'Explorateur ou un gestionnaire de fichiers sur la fenêtre : un fichier `.ly` s'ouvre, et tout autre (MusicXML, MIDI, un enregistrement, une page numérisée) est importé. Pour les autres types de fichiers, voir [Import et export](import-export.md).

Appuyez sur **Ctrl+S** pour sauvegarder. Euterpes sauvegarde exactement le texte que vous voyez. Si un autre programme a modifié le fichier depuis qu'Euterpes l'a lu, la question vous est d'abord posée, et cette version est conservée à côté sous un autre nom.

## Thèmes et langue

*Affichage ▸ Thème du programme* (ou les Options) propose Suivre Windows (sous Linux, Suivre le système), Clair, Sombre, Sépia, Minuit, Noir et Contraste élevé. Le choix est mémorisé. *Options ▸ Général ▸ Langue* choisit la langue, utilisée à partir du prochain lancement, et *Options ▸ Accessibilité* la taille de tout le programme, de 100 à 200 %. Les Options proposent aussi *Couper les longues lignes de l'éditeur au bord de la fenêtre* : désactivé par défaut, pour qu'une longue mesure reste sur une seule ligne du texte ; cochez-le pour que le texte revienne à la ligne à la largeur du panneau.

## Mises à jour

Environ quatre secondes après le démarrage, Euterpes envoie une seule requête HTTPS vers `https://dutrairs.github.io/Euterpes/version.json`. Elle indique la version du programme dans l'agent utilisateur et rien d'autre. Si une version plus récente existe, un petit avis dit en une phrase ce qu'il y a de nouveau et propose **Télécharger** ; il apparaît une fois par version. **Télécharger** ouvre le Snap Store pour un snap, le dernier `.deb` pour une installation par `.deb`, le Microsoft Store sous Windows, et sinon les téléchargements du site. Sous Windows, l'avis attend que le Microsoft Store propose la nouvelle version, ce qui peut prendre quelques jours après sa sortie. Les échecs sont silencieux.

Pour désactiver la vérification, décochez *Aide ▸ Rechercher des mises à jour au démarrage*, ou *Rechercher des mises à jour au démarrage* dans les Options.

## Désinstaller

Utilisez *Paramètres ▸ Applications* ou le désinstallateur du dossier d'installation. Il affiche une case non cochée, **Delete the library, the settings, the logs and the caches** (le texte de cette case n'existe qu'en anglais) : cliquez sur *OK* sans la cocher et seul le programme est supprimé, pour réinstaller sans rien perdre. Voir [Confidentialité](privacy.md#where-your-data-lives) pour savoir ce qui est où.

## Lancer depuis les sources

Les développeurs peuvent lancer Euterpes depuis un environnement Python 3.12 ; voir [Développement](development.md).
