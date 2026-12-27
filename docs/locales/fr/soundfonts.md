# Vos propres soundfonts

Euterpes utilise un petit synthétiseur intégré et ne nécessite rien d'autre. Pour un son plus naturel, téléchargez l'une des soundfonts gratuites que propose Options, ou apportez tout fichier SoundFont 2 (`.sf2`). Le programme n'en fournit aucune et ne la télécharge que sur demande.

## Depuis l'installateur

L'installateur Windows propose, sur sa page Sound, l'une des trois soundfonts General MIDI gratuites ci-dessous, ou aucune. La page Sound de l'installateur n'existe qu'en anglais : ses choix sont donc nommés ici tels qu'il les affiche :

| Choix | Soundfont | Taille | Licence |
|---|---|---|---|
| None | synthétiseur intégré | aucun téléchargement | |
| Light | TimGM6mb | environ 6 Mo | GPL 2 |
| Standard (recommended) | GeneralUser GS 2.0.3 | environ 32 Mo | licence GeneralUser GS |
| Best | MuseScore General | environ 216 Mo | MIT |

Le fichier est téléchargé pendant l'installation, avec une barre de progression, depuis une adresse fixe, puis vérifié par la somme de contrôle SHA-256 d'une version connue du fichier ; un fichier qui ne correspond pas est refusé. Il est placé dans le dossier `Soundfonts` des données locales, choisi pour la musique et la note de l'accordeur (piano à queue), puis listé sous *Vos soundfonts* dans Options. Si le téléchargement échoue ou est annulé, Euterpes utilise son synthétiseur intégré.

Une installation silencieuse ne télécharge rien sauf demande explicite : `/SOUNDFONT=light`, `standard` ou `best`.

## Télécharger depuis Options

Ouvrez Options, puis Son. Sous *Soundfonts gratuites à télécharger* se trouvent les trois choix de l'installateur (Léger, Standard et Supérieur ; Light, Standard et Best dans le tableau ci-dessus), avec taille et licence.

En dessous, sous *Juste pour s'amuser*, se trouvent des soundfonts ludiques que l'installateur ne propose pas :

| Soundfont | Taille | Licence | Ce que c'est |
|---|---|---|---|
| Chiptune: THV bChipFreak | environ 1 Mo | CC BY 4.0, Jayvee Enaguas | style 8 bits, chaque instrument General MIDI en ondes carrées, en dents de scie et en bruit (en cours de développement) |
| Toy keyboard: Hi-Fi Toy Keyboard | environ 9 Mo | CC0 | une harpe, un accordéon, une flûte, un célesta jouets et plus |
| Cartoon: LibreAnimals | environ 1 Mo | CC0 | quelques sons de jeux de dessins animés : piano, marimba, harpe sous-marine, chœur |

Elles ne conviennent pas à toutes les pièces (celle des dessins animés a quatre instruments, et les autres omettent certains instruments General MIDI, joués alors au piano).

- **Télécharger** récupère le fichier, avec une barre de progression et **Annuler**, depuis une adresse fixe (pour les trois de l'installateur, celle de l'installateur lui-même), puis ne le conserve que si son SHA-256 est correct. Il joue immédiatement la musique (son piano à queue) ; le bouton devient *En cours d'utilisation*.
- **Utiliser** revient à un fichier téléchargé précédemment, sans nouveau téléchargement. Le changement ne supprime jamais les autres.
- **Supprimer** le retire de l'ordinateur, après confirmation. S'il était actif, le synthétiseur intégré prend le relais.

Les soundfonts téléchargées restent dans le dossier `Soundfonts` des données locales, à côté de vos copies ajoutées, et figurent également sous *Vos soundfonts*. **Ouvrir le dossier des soundfonts** permet de voir ou d'ajouter des fichiers à la main.

## En ajouter une

Tout fichier SoundFont 2 est accepté, quelle que soit sa provenance.

Ouvrez Options, puis Son.

1. Appuyez sur *Ajouter une soundfont…* et choisissez un `.sf2`. Cochez d'abord « Conserver une copie dans le dossier du programme » si le fichier doit être copié dans `Soundfonts` ; sinon, il reste à son emplacement et y est lu.
2. Les préréglages sont listés (nom, banque, programme). Le premier joue immédiatement la musique.
3. Choisissez « Son de la musique » et « Son de la note de l'accordeur » dans les listes, puis appuyez sur **Appliquer** ou **OK**. La note de l'accordeur prend le même préréglage que la musique quand une soundfont est ajoutée ou utilisée ; choisissez-en un autre, ou *Note d'accordage simple*, dans sa liste. Un échantillon bouclé se tient aussi longtemps que voulu ; un échantillon ponctuel ne joue qu'une fois.
4. Vos soundfonts apparaissent sous « Vos soundfonts », chacune avec **Utiliser** ou **En cours d'utilisation** (celle qui joue est en gras) et **Supprimer** ou **Retirer de la liste**. **Supprimer** retire une copie créée par Euterpes après confirmation ; **Retirer de la liste** oublie un fichier utilisé là où il se trouve, et y laisse le fichier. Votre original n'est jamais supprimé. « Synthétiseur intégré », dans la même liste, cesse d'utiliser une soundfont tout en conservant le fichier.

L'ajout, **Utiliser**, **Supprimer** et **Retirer de la liste** prennent effet immédiatement, sans attendre **Appliquer** et sans redémarrer le son. Si le fichier est illisible (endommagé, mauvais format, déplacé ou supprimé), Options explique pourquoi et le synthétiseur intégré joue.

## Fonctions prises en charge

Préréglages et instruments, plages de touches et de vélocité, note de base et accordage, boucles, enveloppe de volume (délai, attaque, tenue, déclin, maintien, relâchement) et atténuation. Les filtres, modulateurs, effets, panoramiques et fichiers SoundFont 3 compressés ne sont pas pris en charge. Les échantillons sont lus à leur première utilisation, donc un gros fichier consomme peu de mémoire.

## Exports

Les exports WAV, FLAC, MP3 et Ogg Vorbis, l'audio d'une pièce ajoutée à la bibliothèque et `render --soundfont` en ligne de commande utilisent le préréglage choisi pour la musique (la ligne de commande utilise uniquement le fichier indiqué). Le clic du métronome reste celui du synthétiseur intégré.

## Confidentialité

Rien n'est envoyé. Le chemin du fichier reste dans vos préférences sur cet ordinateur. Un téléchargement, seulement sur demande, récupère le fichier là où il est publié : GitHub pour Light et Standard, le clavier jouet et celle des dessins animés, le miroir MuseScore de l'OSU Open Source Lab pour Best, et l'Internet Archive pour la chiptune.

## Sur Android

*Options ▸ Son* sur le téléphone ajoute tout fichier SoundFont 2 et télécharge la même liste, chaque fichier vérifié par son SHA-256. La partition joue dans le son choisi une fois que le téléphone l'a rendue ; la note de l'accordeur reste la note simple. Voir [Euterpes sur Android](android.md).
