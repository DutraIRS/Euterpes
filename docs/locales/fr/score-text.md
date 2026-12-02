# Texte de partition et édition

Une partition est un fichier texte LilyPond `.ly`. Euterpes utilise ce texte comme document canonique et en analyse un sous-ensemble pris en charge pour l’affichage et la lecture. Cela évite de maintenir un modèle de partition éditable distinct qui pourrait diverger du fichier.

## Modèle d’édition

Ouvrez ou rédigez la partition dans l’éditeur de texte. La vue en direct reflète le texte analysé ; ce n’est pas un éditeur de notation autonome. L’enregistrement conserve le texte saisi au lieu de le régénérer depuis la vue rendue. Si l’analyseur ne comprend pas une construction, sa représentation peut être incomplète. Sauvegardez les partitions importantes avant modification.

Structure minimale :

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Cet exemple illustre la notation LilyPond ; il ne garantit pas que l’analyseur actuel prenne en charge toutes les commandes. Consultez l’exemple du projet `euterpes/resources/scores/welcome.ly`.

## Gravure

Le canevas intégré affiche immédiatement la partition en mode interactif. Si LilyPond est installé, l’application peut l’utiliser pour un aperçu gravé. Ce sont deux moteurs distincts : le canevas privilégie la réactivité, tandis que LilyPond produit un résultat de qualité imprimée.

## Compatibilité et sécurité

Euterpes n’implémente pas l’intégralité du langage LilyPond. La partie courante du langage inclut les dix pièces de la bibliothèque, les hauteurs relatives et absolues dans toutes les langues de nommage de notes de LilyPond, ainsi que les accords, liaisons, liaisons de phrasé, triolets (y compris `\scaleDurations`), notes d'agrément et voix ou portées multiples.

Le Scheme complexe, les graveurs personnalisés et les commandes non prises en charge peuvent ne pas apparaître dans la vue en direct. Le code source LilyPond peut exécuter du Scheme lors de la compilation ; ne compilez pas une partition non fiable sans l’avoir examinée. Les importateurs et formats pris en charge sont encore en développement ; consultez l’application et les tests du dépôt pour connaître le comportement exact de la version utilisée.