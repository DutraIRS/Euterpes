# La bibliothèque

La bibliothèque est un dossier où Euterpes conserve vos pièces ensemble, à la manière dont Calibre conserve des livres.

![La page Bibliothèque](../../../website/assets/screenshots/library-light.png)

## Choisir son emplacement

L'installateur Windows le demande sur sa page *Library* ; l'emplacement proposé est *Documents\Euterpes\Library*, ou le dossier utilisé précédemment. Choisissez n'importe quel dossier. Une nouvelle installation conserve l'emplacement existant sans y rien ajouter. Avec le zip portable et sous Linux, où aucun installateur ne le demande, Euterpes demande plutôt **Où doit-elle se trouver ?** au premier lancement. Vous pourrez le modifier plus tard avec **Changer l'emplacement de la bibliothèque…** sur la page Bibliothèque ; **Choisir une bibliothèque…** apparaît s'il n'en existe pas encore.

Une bibliothèque neuve contient dix pièces d'essai, rangées dans des dossiers par époque puis par auteur (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`) :

- Seikilos, *L'Épitaphe de Seikilos*, sous *Antiquité* (la partition avec laquelle Euterpes s'ouvre, accompagnée de son dessin)
- Bach, *Polonaise en fa majeur*
- Petzold, *Menuet en sol* (ses huit premières mesures : l'ancienne partition d'ouverture d'Euterpes)
- Mozart, *Menuet KV 2*
- Beethoven, *Sonate pour piano no 1, I. Allegro*
- Chopin, *Nocturne op. 9 no 2*
- Debussy, *Clair de lune*
- Rachmaninov, *Prélude op. 3 no 2*
- Beethoven, *Symphonie no 5, I. Allegro con brio* et *Concerto pour piano no 3, I. Allegro con brio* : premiers mouvements complets, partitions de douze et dix-sept portées, avec instruments transpositeurs et un son pour chacun, pour essayer la mise en page et la lecture d'un orchestre. Elles sont gravées à partir des sources LilyPond du Mutopia Project, qu'Euterpes ouvre telles qu'elles ont été écrites.

Les pièces fournies par les nouvelles versions sont ajoutées une fois à une bibliothèque créée par une ancienne version ; une pièce supprimée n'est pas remise.

La préparation et la génération de l'audio s'effectuent en arrière-plan, comme l'indique la page pendant leur exécution.

## Parcourir et ouvrir

Ouvrez **Bibliothèque** (**Ctrl+5**). La **Recherche** au-dessus de l'arborescence conserve les pièces dont le titre, le compositeur, le numéro de catalogue, l'année, le caractère, la source ou le dossier contient tous les mots saisis ; majuscules et accents sont ignorés. L'arborescence reflète exactement celle des dossiers de la bibliothèque : chaque dossier est une catégorie, chaque pièce une feuille. Les noms de dossier sont en kebab-case sur le disque et affichés avec des initiales capitales (`late-romantic` devient *Late Romantic*) ; une pièce affiche son titre. Cliquez sur l'une d'elles pour voir son compositeur, numéro de catalogue, année, caractère, source et licence. Si son dossier contient un PDF, ses douze premières pages apparaissent à côté des détails et peuvent être parcourues.

## L'organiser

**Nouvelle catégorie…**, à côté de *Ajouter une pièce…*, crée une catégorie. Cliquez avec le bouton droit dans l'arborescence pour y accéder aussi, ainsi qu'à **Renommer la catégorie…** et **Supprimer la catégorie** (uniquement si elle est vide). Pour une pièce, **Renommer la pièce…** lui donne un nouveau titre ; son dossier et les fichiers portant son nom (`.ly`, `.pdf`, `.wav`, `.mid`) reçoivent le nom correspondant. **Supprimer la pièce…** demande confirmation, puis déplace son dossier vers la corbeille, d'où il peut être restauré. **Afficher dans le dossier** ouvre le dossier d'une pièce ou d'une catégorie dans le gestionnaire de fichiers. Faites glisser une pièce ou une catégorie sur une autre catégorie pour l'y déplacer, ou sur l'espace vide pour la déplacer à la racine. Chaque action est immédiatement appliquée aux dossiers du disque, afin que la bibliothèque et la page restent identiques. Cela fonctionne dans l'autre sens : créez, renommez, déplacez ou supprimez des dossiers dans le gestionnaire, ou modifiez le `metadata.json` d'une pièce, et la page affiche le changement un instant plus tard. Une bibliothèque créée par une ancienne version, avec les pièces directement dans un dossier d'époque, est réorganisée par époque et auteur à la prochaine ouverture ; les pièces placées ailleurs ne bougent pas.

**Ouvrir ce morceau** ouvre la pièce dans la page Écrire comme partition **nouvelle et non sauvegardée**. Un double-clic dans l'arborescence l'ouvre immédiatement, sans passer par le bouton. La bibliothèque elle-même n'est jamais modifiée par les changements apportés à la copie. Sauvegardez-la pour conserver vos modifications (**Ctrl+S**).

## Ajouter une pièce

Appuyez sur **Ajouter une pièce…** sur la page Bibliothèque, ou sur **Ctrl+Maj+I** (*Fichier ▸ Ajouter à la bibliothèque…*), puis choisissez un fichier à importer : LilyPond, MusicXML, MEI, ABC, MIDI, LaTeX, numérisation ou enregistrement (voir [Import et export](import-export.md)). Un fichier LilyPond est importé tel qu'il est écrit, avec les images qu'il cite et qui se trouvent à côté. La partition ouverte n'est jamais modifiée. Euterpes lit le fichier et propose un titre et un compositeur. Vérifiez-les, renseignez *Numéro de catalogue*, *Année*, *Caractère*, *Source*, *Licence* et *Dossier* (par exemple `romantic/chopin`), puis confirmez. Euterpes génère alors le PDF, le MIDI et l'audio de la pièce.

## Contenu sur le disque

Chaque pièce dispose d'un dossier nommé d'après elle et contenant :

- la source LilyPond (`.ly`),
- son fichier MIDI,
- son PDF gravé,
- son audio (WAV : une pièce que vous ajoutez joue dans la soundfont choisie dans les Options ; les pièces fournies avec Euterpes, et l'audio généré de nouveau, utilisent le synthétiseur intégré),
- `metadata.json`.

Les dossiers situés au-dessus de celui d'une pièce peuvent être organisés par compositeur, époque ou tout autre critère, à la profondeur souhaitée, depuis la page ou le gestionnaire de fichiers. Un dossier contenant `metadata.json` est une pièce. Vous pouvez copier, sauvegarder ou synchroniser le dossier de bibliothèque comme tout autre.

L'audio d'une bibliothèque créé par une ancienne version est régénéré une fois, en arrière-plan.

Les pièces fournies avec Euterpes appartiennent au domaine public ou sont sous licence Creative Commons Attribution-Partage dans les mêmes conditions ; chacune affiche sa source et sa licence dans ses détails.
