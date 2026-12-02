# Premiers pas

## Configuration requise

- Windows 10 ou ultérieur, 64 bits, ou un bureau Linux 64 bits : testé sous Debian 13 ; Ubuntu 24.04 ou ultérieur et les autres distributions avec glibc 2.39 ou ultérieure devraient fonctionner.
- Un périphérique de sortie audio.
- Facultatif : un clavier MIDI ou un microphone, pour [s'exercer](practice.md) et [enregistrer](recording.md).
- Facultatif : [LilyPond](https://lilypond.org/) 2.24 ou ultérieur, pour une gravure de qualité imprimerie.
- Facultatif : [Audiveris](https://audiveris.github.io/audiveris/), pour lire des partitions numérisées.

## Installer

1. Téléchargez **Euterpes-Setup.exe** depuis la [dernière version](https://github.com/DutraIRS/Euterpes/releases/latest) et lancez-le. Ou décompressez **Euterpes-Portable.zip** et lancez `Euterpes.exe`.
2. L'installateur peut aussi créer une icône sur le bureau et associer les fichiers `.ly` à Euterpes, pour les ouvrir d'un double-clic.

Sous Linux, installez **Euterpes-Linux-amd64.deb** sur Debian ou Ubuntu (`sudo apt install ./Euterpes-Linux-amd64.deb`), ou décompressez **Euterpes-Linux-x86_64.tar.gz** où vous voulez et lancez `Euterpes/Euterpes`. Sur un système équipé de Flatpak, téléchargez [**Euterpes-Linux-x86_64.flatpak**](https://github.com/DutraIRS/Euterpes/releases/latest/download/Euterpes-Linux-x86_64.flatpak) depuis la version publiée, installez ce fichier local avec `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, puis lancez `flatpak run io.github.dutrairs.euterpes` ; ce n’est pas un paquet Flathub. Le son nécessite PortAudio (`libportaudio2`), que le .deb installe ; pour une gravure de qualité d’impression, `sudo apt install lilypond`. Flatpak peut lire votre dossier personnel et utiliser les périphériques audio.

Euterpes n'exige ni compte ni internet.

## Le premier lancement

**Vous devriez voir** la page Write avec le *Song of Seikilos* ouvert : le texte LilyPond à gauche, la portée à droite et la barre de lecture en bas.

Deux choses peuvent être proposées une seule fois :

- **Choisir votre bibliothèque.** Choisissez un dossier pour votre [bibliothèque](library.md). Par défaut : *Documents\Euterpes\Library*. Dix morceaux à essayer y sont placés. Après l'installateur Windows, qui l'a déjà demandé, cette étape est omise et la bibliothèque est aussitôt remplie.
- **Orpheus' Journey.** Une courte aventure qui enseigne le programme, compétence par compétence. Choisissez *Begin the adventure* ou *Not now*. Elle reste dans le menu **Help**.

## La fenêtre

Une barre à gauche choisit la page :

| Page | Raccourci | Pour |
|---|---|---|
| Write | Ctrl+1 | Le texte et la portée. |
| Practice | Ctrl+2 | Jouer votre partie. |
| Tuner | Ctrl+3 | Accorder un instrument. |
| Metronome | Ctrl+4 | Un clic avec un pendule oscillant. |
| Composition | Ctrl+5 | Ajouter des portées d'instruments. |
| Library | Ctrl+6 | Vos morceaux. |

Sous la barre : **Donate** (Euterpes est gratuit ; Donate ouvre Ko-fi) et **Options** (Ctrl+,).

La barre du bas contient Play, Stop, le tempo, un bouton vers le métronome, les interrupteurs du microphone et du son, et un compteur de problèmes du texte.

## Ouvrir une partition

Appuyez sur **Ctrl+O** et choisissez un fichier `.ly`. Vous pouvez aussi lancer Euterpes avec un fichier : `Euterpes.exe piece.ly`. Pour les autres types de fichiers, voyez [Import et export](import-export.md).

**Ctrl+S** enregistre. Euterpes enregistre exactement le texte que vous voyez.

## Thèmes

*View ▸ Theme* (ou Options) propose Follow Windows (sous Linux, Follow the system), Light, Dark, Sepia, Midnight et High contrast. Le choix est mémorisé.

## Mises à jour

Environ quatre secondes après le démarrage, Euterpes envoie une seule requête HTTPS vers `https://dutrairs.github.io/Euterpes/version.json`. Elle indique la version du programme dans l'agent utilisateur et rien d'autre. Si une version plus récente existe, un petit avis propose **Download** (ouvre la page des versions) ; il apparaît une fois par version. Les échecs sont silencieux.

Pour désactiver la vérification, décochez *Help ▸ Check for updates at startup* ou *Check for updates at startup* dans Options.

## Désinstaller

Utilisez *Paramètres ▸ Applications* ou le désinstallateur du dossier d'installation. Il demande s'il faut supprimer **votre bibliothèque et toutes les données d'Euterpes** (réglages, journaux, caches, copies de soundfonts). Par défaut, tout est conservé, pour réinstaller sans rien perdre. Voyez [Confidentialité](privacy.md) pour savoir ce qui est où.

## Lancer depuis les sources

Les développeurs peuvent lancer Euterpes depuis un environnement Python 3.12 ; voyez [Développement](development.md).
