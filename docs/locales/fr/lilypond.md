# Gravure avec LilyPond

Euterpes dessine lui-même la partition en direct pendant la saisie. Pour la page imprimée, il peut aussi confier la partition à [LilyPond](https://lilypond.org), le graveur pour lequel ce format a été conçu. LilyPond est **facultatif** : Euterpes ne le télécharge ni ne l'installe, et tout le reste fonctionne sans lui.

## Ce que vous obtenez

Lorsque Euterpes trouve LilyPond, le menu **Exporter** propose quatre entrées supplémentaires :

- **Exporter en PDF avec LilyPond**, et les équivalents en **PNG** et **SVG**.
- **Aperçu avant impression avec LilyPond** : les pages dans une fenêtre à défilement. Zoomez, dézoomez ou ajustez la largeur. Cliquez près d'une note pour accéder à son texte dans l'éditeur. (LilyPond relie les notes au texte ; Euterpes choisit le lien le plus proche du clic : cliquez donc près de la tête de note.)

La gravure prend de quelques secondes à une minute et s'effectue en arrière-plan. Le fichier n'est écrit que là où vous l'avez choisi. Une image de plusieurs pages est écrite sous la forme `nom-1.png`, `nom-2.png`, etc.

Si LilyPond refuse la partition, une fenêtre affiche son message et les lignes concernées. **Aller à la ligne** sélectionne cet emplacement dans le texte.

Sans LilyPond, ces entrées sont cachées. Les exports PDF, PNG et SVG intégrés restent disponibles.

Un fichier gravé par LilyPond conserve une copie de la partition, comme les exports propres à Euterpes ; il peut donc être rouvert ici sans perte. Voir [Une copie de la partition dans chaque fichier](import-export.md#une-copie-de-la-partition-dans-chaque-fichier).

## Indiquer son emplacement à Euterpes

Euterpes cherche, dans cet ordre, l'emplacement choisi dans **Options**, votre `PATH`, les dossiers d'installation habituels de Windows (`Program Files\LilyPond*` et `Programs\LilyPond*` dans le dossier local des applications), puis `lilypond.exe` dans un dossier choisi. La partie **LilyPond** d'*Options ▸ Son* indique s'il a été trouvé et où, permet de choisir son fichier ou dossier, et propose **Rechercher de nouveau** pour après une installation. Si vous choisissez un emplacement vide, Euterpes n'utilise pas silencieusement un autre programme.

En ligne de commande : `euterpes-cli export piece.ly -o piece.pdf --engraver lilypond`.

## Sécurité

LilyPond exécute une partition comme un programme : les fichiers peuvent utiliser `\include` et contenir du code Scheme (`#( ... )`). Euterpes demande donc :

- une confirmation avant de graver une partition contenant `\include` ou du Scheme, afin qu'une partition téléchargée ne puisse exécuter du code sans avertissement. N'acceptez que pour des partitions écrites par vous ou dignes de confiance : le code dispose des mêmes accès que vous à l'ordinateur ;
- et lance LilyPond sans shell, avec une limite de temps (le programme est arrêté s'il prend trop de temps) et dans un dossier temporaire systématiquement supprimé ensuite, la partition étant passée comme fichier dans ce dossier.

LilyPond n'a plus de mode sûr : ses développeurs l'ont retiré en 2.23.12 car il était impossible à sécuriser, et les versions ultérieures renvoient une erreur si on le demande. Euterpes ne demande le mode sûr (`-dsafe`) qu'aux anciennes versions qui le proposent encore.

Rien n'est envoyé.

## Limites

- Le pointer-cliquer utilise les liens écrits par LilyPond dans ses pages SVG. Les partitions avec `\pointAndClickOff` n'en fournissent pas, et l'aperçu se contente d'afficher les pages.
- L'aperçu est un instantané : après une modification du texte, ouvrez-le de nouveau.
