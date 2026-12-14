# Texte de partition

Une partition est un fichier texte LilyPond `.ly`. Euterpes utilise ce texte comme seule copie de la partition et le lit dans un modèle pour la dessiner, la jouer et la modifier sur la portée. Sauvegarder écrit exactement le texte que vous voyez. Voir [Écrire de la musique](writing.md) pour le modifier.

Une partition minimale :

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

Le fichier fourni `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly` (*L’Épitaphe de Seikilos*, avec un dessin au-dessus du nom du compositeur, une page de texte sous la musique, et ses paroles en grec et en lettres latines) est un exemple plus complet.

## Ce qui est compris

Euterpes lit la partie courante de LilyPond, y compris les dix pièces de la bibliothèque :

- les hauteurs relatives et absolues, dans toutes les langues de noms de notes de LilyPond (aussi choisies avec `\include "english.ly"`),
- les accords, liaisons de prolongation, liaisons de phrasé, n-olets (aussi `\scaleDurations`), notes d’agrément, et plusieurs voix et portées (`\new Staff`, `\new PianoStaff`, `\parallelMusic`, `\change Staff`),
- les clés, tonalités, chiffrages de mesure, indications de tempo et reprises,
- les fichiers placés à côté de la partition et inclus avec `\include`, affichés et joués ; leurs
  notes se modifient dans leur propre fichier,
- `\break` et `\pageBreak`,
- la taille, la couleur et le style qu'un markup demande, et les commandes de markup qu'un fichier
  définit pour lui-même sans Scheme,
- la feuille, la taille de portée, les espacements, les numéros de page et le pied de page que fixe
  `\paper`,
- un `\markup` de premier niveau avant un `\score`, imprimé au-dessus de sa musique,
- les nuances, articulations, points d’orgue, trilles et les autres ornements et signes courants,
- la pédale forte (`\sustainOn`, `\sustainOff`), le texte sur les notes (`^"dolce"`, `-\markup`),
- les noms courts qu'un fichier donne lui-même à des signes, lus comme le fichier les définit : avec `sn = \sustainOn`
  et `sf = \sustainOff`, `\sf` relâche la pédale au lieu de signifier un sforzando,
- une image au-dessus du nom du compositeur : `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` dans le `\header`, le PNG à côté de la partition (16 est sa hauteur en
  interlignes), l’image et le nom centrés l’un sur l’autre à la marge droite ; ou
  au-dessus du titre, comme `dedication` ; LilyPond 2.24 et ultérieur l’impriment aussi,
- du texte sous la musique : chaque `\markup` de premier niveau placé après est un paragraphe, avec de l’espace
  entre les paragraphes : `\justify-string` remplit la largeur (Euterpes met aussi un alinéa à sa première
  ligne ; LilyPond non), `\wordwrap-string` le compose en drapeau, `\fill-line` centre une ligne,
  `\center-column { ... }` centre plusieurs lignes gardées ensemble, chacune dans son propre `\italic`
  ou `\bold` ; `\with-url` crée un lien qui s’ouvre d’un clic,
- les portées masquées tant qu’elles sont vides, y compris sur la première ligne, avec
  `\with { \override VerticalAxisGroup.remove-first = ##t }`.

Les liaisons de phrasé, liaisons de prolongation, articulations, points d’orgue, trilles et nuances sont dessinés sur la portée.

Ce qu’Euterpes ne comprend pas est conservé dans le texte, jamais supprimé, et signalé comme un problème : souligné dans le texte, expliqué quand la souris s’arrête dessus, et compté dans la barre du bas. Le reste de la partition s’affiche et se joue quand même. Ce que le lecteur conserve sans le dessiner n’est pas un problème.

## Les ajouts propres à Euterpes

Un fichier peut porter des données que seul Euterpes lit (par exemple la provenance d’une image), de deux
façons sans danger pour LilyPond :

- **des champs `\header` personnalisés**, dont les noms peuvent contenir des traits d’union (`euterpes-source = "..."`) ;
  LilyPond conserve sans se plaindre les champs d’en-tête inconnus, et
- **des fonctions sans effet dont les arguments sont de simples chaînes**, définies dans un bloc en haut du fichier
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) et appelées au premier niveau,
  dans la musique ou autour de la musique (`\euterpes-note "from page 12 of the scan"`). Le fichier se compile
  avec n’importe quel LilyPond sans include, et Euterpes conserve chaque appel et ses arguments octet pour octet.

Les deux sont lus en silence : ce ne sont pas des problèmes, et aucune note n’est perdue à cause d’eux.

## Deux moteurs de gravure

La portée que vous modifiez vient du moteur de gravure en direct d’Euterpes : rapide, et assez bon pour lire et modifier. Pour la page que vous imprimez, LilyPond grave mieux le même texte. Voir [Gravure avec LilyPond](lilypond.md).

## Sécurité

Le lecteur d’Euterpes n’exécute jamais de code Scheme. LilyPond, lui, le fait quand il grave : ne gravez donc pas une partition de source non fiable sans l’avoir lue. Voir [Confidentialité](privacy.md#safety-of-score-files).