# Foire aux questions

## Euterpes est-il prêt pour la création quotidienne de partitions ?

Non. Il s’agit d’un logiciel en pré-alpha. Conservez des copies de sauvegarde de vos sources et attendez-vous à des limites de l’analyseur ou de l’interface. Aucune version stable n’est encore disponible.

## Prend-il en charge tous les fichiers LilyPond ?

Non. Euterpes analyse un sous-ensemble documenté et évolutif. La syntaxe non prise en charge peut être conservée dans le texte tout en étant absente de la vue en direct ou affichée différemment. LilyPond reste la référence pour la gravure complète.

## Dois-je installer LilyPond ?

Non, pas pour la vue interactive de partition intégrée. LilyPond est facultatif et sert à l’intégration de l’aperçu/de la sortie gravée. Évitez de compiler des fichiers `.ly` non fiables, car LilyPond prend en charge le Scheme exécutable.

## Pourquoi la lecture est-elle silencieuse ?

Vérifiez que Windows dispose d’un périphérique de sortie actif et qu’Euterpes n’est pas coupé dans le mélangeur de volume. Le matériel audio et les pilotes varient ; il convient de tester la lecture sur la machine cible.

## Puis-je importer une numérisation ou un fichier MIDI ?

Les travaux d’importation sont en cours. Ne comptez pas sur un flux d’importation précis sauf s’il est présent et documenté dans la version exacte que vous utilisez. La feuille de route prévoit la reconnaissance de partitions par des moteurs OMR externes et des voies de conversion ; cela ne signifie pas qu’une fonction OCR livrée et stable soit disponible.

## Puis-je m’entraîner avec un microphone ou un clavier MIDI ?

Ce sont des orientations prévues, et non des fonctionnalités actuellement prises en charge promises aux utilisateurs. Consultez [la feuille de route](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md).

## Où signaler un défaut ?

Utilisez le [suivi des problèmes GitHub](https://github.com/DutraIRS/Euterpes/issues). Indiquez le système d’exploitation, la version de Python, les étapes pour reproduire le problème et un fichier de partition minimal si vous pouvez le partager sans risque.
