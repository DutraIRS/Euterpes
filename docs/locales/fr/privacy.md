# Confidentialité

## Ce qui quitte votre ordinateur

**Rien, hormis une petite vérification des mises à jour et les téléchargements demandés.** Euterpes n'a ni compte, ni télémétrie, ni publicité, et ne charge rien depuis Internet pendant votre travail. Voici toutes les requêtes réseau possibles :

| Moment | Contacté par Euterpes | Données envoyées |
|---|---|---|
| Environ 4 secondes après le démarrage (désactivable) | `https://dutrairs.github.io/Euterpes/version.json` | Une requête HTTPS avec `User-Agent: Euterpes/<version>`. Aucune partition, préférence ou identité. Les échecs sont silencieux. |
| Clic sur un lien, **Faire un don**, *Aide ▸ Documentation*, ou **Télécharger** dans l'avis de mise à jour | Le navigateur ouvre la page | Rien depuis Euterpes. |
| **Signaler sur GitHub…** dans la fenêtre d'erreur | Le navigateur ouvre un formulaire de ticket vide, avec un titre | Rien jusqu'à ce que vous y colliez le rapport et l'envoyiez. |
| Installation avec une soundfont choisie sur la page Sound de l'installateur | GitHub, ou le miroir MuseScore de l'OSU Open Source Lab pour Best | Un téléchargement HTTPS du fichier, sans information sur vous ou l'ordinateur. |
| **Télécharger** près d'une soundfont gratuite dans *Options ▸ Son* | Les adresses de l'installateur pour ses trois ; GitHub ou l'Internet Archive pour les fantaisistes | Un téléchargement HTTPS vérifié par SHA-256, avec `User-Agent: Euterpes/<version>`. Rien sur vous ou l'ordinateur. |
| Vous ajoutez un bloc de texte LaTeX, aucun programme LaTeX n'est trouvé, et vous acceptez de télécharger Tectonic (Windows) | GitHub, pour une version fixe de Tectonic | Un téléchargement HTTPS, conservé seulement si sa somme SHA-256 est correcte. La première fois que Tectonic compose un bloc, il télécharge lui-même depuis Internet les paquets TeX dont il a besoin. |

Pour arrêter la vérification, décochez *Aide ▸ Rechercher des mises à jour au démarrage* (ou son équivalent dans Options). Euterpes n'effectue alors aucune requête réseau de sa propre initiative.

Sur Android, il n'y a pas de vérification des mises à jour : l'application ne va sur Internet que pour télécharger une soundfont que vous choisissez dans *Options ▸ Son*, et ses liens web s'ouvrent dans votre navigateur.

LilyPond, homr, son lecteur de texte, un programme LaTeX et les soundfonts s'exécutent ou sont lus **sur cet ordinateur**. Leur travail n'est jamais envoyé.

## Le microphone

Le microphone ne s'ouvre que pendant l'écoute de l'accordeur, de l'exercice (jeu de rythme, déchiffrage et dictée compris) ou de l'enregistrement. Le son est analysé à l'arrivée pour trouver la hauteur, **jamais envoyé** ni écrit dans les journaux. Il n'est conservé que si vous cochez **Enregistrer cette séance** sur la page Exercice en jouant au microphone. Il reste alors dans `Documents\Euterpes\Recordings` jusqu'à sa suppression, depuis *Enregistrements…* ou manuellement. L'enregistrement en notation ne garde les notes jouées qu'en mémoire ; libre à vous de sauvegarder ou d'abandonner la partition écrite à partir d'elles.

Les boutons **microphone** et **son** de la barre inférieure prennent le pas sur tout le reste : le premier garde le microphone fermé, le second coupe le programme entier. Leur état est mémorisé.

## Emplacement des données

| Donnée | Emplacement |
|---|---|
| Partitions | Là où vous les sauvegardez. |
| Sur Android, une partition aux modifications non sauvegardées | Le stockage privé de l'application, exclu des sauvegardes de l'appareil, jusqu'à ce que vous la sauvegardiez ou l'abandonniez. |
| Bibliothèque : LilyPond, MIDI, PDF, audio et `metadata.json` | Dossier choisi, par défaut *Documents\Euterpes\Library*. |
| Préférences et progression de l'aventure | Registre, sous `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| Suggestions d'exercice | `practice-progress.json` dans `%LOCALAPPDATA%\Euterpes`. Compteurs seulement, jamais vos notes ni le nom du morceau. 200 pièces au plus. **Oublier mon historique** le supprime. |
| Journaux | `%LOCALAPPDATA%\Euterpes\Logs`, rotation vers 1 Mo, quatre fichiers. Erreurs seulement, pas votre musique. |
| Soundfonts téléchargées, et copies de celles ajoutées avec *Conserver une copie* | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Tectonic, si vous laissez Euterpes le télécharger | `%LOCALAPPDATA%\Euterpes\Tools` |
| Copie du texte de la partition | Dans chaque fichier exporté (PDF, images, MIDI, MusicXML, audio), récupérée sans perte à la réouverture. Le destinataire reçoit aussi cette copie, commentaires inclus ; désactivation dans *Options ▸ Général* ([détails](import-export.md#une-copie-de-la-partition-dans-chaque-fichier)). |

La fenêtre d'erreur affiche la trace complète. **Copier le rapport** la place dans le presse-papiers en remplaçant votre dossier personnel par `~`, afin que votre nom d'utilisateur ne soit pas partagé.

## Sécurité des partitions

Un fichier `.ly` peut contenir du code Scheme. Le lecteur d'Euterpes ne l'exécute jamais. LilyPond l'exécute lors de la gravure, avec vos accès à l'ordinateur (il n'a plus de mode sûr depuis la 2.23.12). Euterpes demande donc confirmation avant de graver une partition contenant `\include` ou du Scheme, puis lance LilyPond avec une limite de temps dans un dossier temporaire. Voir [Gravure avec LilyPond](lilypond.md#sécurité).

## Tout supprimer

Une fois le programme retiré, le désinstallateur affiche une case non cochée, **Delete the library, the settings, the logs and the caches** (le désinstallateur n'existe qu'en anglais). Cliquez sur *OK* sans la cocher pour supprimer seulement le programme ; cochez-la d'abord pour supprimer aussi bibliothèque, réglages, journaux et données locales. Une désinstallation silencieuse (`/VERYSILENT`) conserve les données sauf avec `/DELETEDATA`. Pour supprimer manuellement, retirez le dossier de bibliothèque, `%LOCALAPPDATA%\Euterpes` et la clé de registre ci-dessus.
