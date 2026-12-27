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
- `\break`, `\pageBreak` et `\noBreak`, et `\autoBreaksOff` (aussi `\autoLineBreaksOff` et `\autoPageBreaksOff`), après quoi les lignes et les pages ne se coupent que là où le fichier le dit,
- la taille, la couleur et le style qu'un markup demande, et les commandes de markup qu'un fichier
  définit pour lui-même sans Scheme,
- la feuille, la taille de portée, les espacements, les numéros de page et le pied de page fixés par `\paper`, et l'endroit où se tient chaque ligne (`line-break-system-details`) : son `Y-offset` est mesuré comme LilyPond le mesure, du haut de la zone de musique de la page au haut de l'encre de la ligne, quoi que la page contienne au-dessus, et `alignment-distances` espace ses portées,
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
- une préface : un `\bookpart` qui ne contient que des markups occupe ses propres pages, `\pageBreak` commençant la suivante, avec `\box \column` encadré et `\justify-line` réparti sur sa `line-width`,
- les portées masquées tant qu’elles sont vides, y compris sur la première ligne, avec
  `\with { \override VerticalAxisGroup.remove-first = ##t }`,
- l'aspect des numéros de mesure au début des lignes, dans `\context { \Score … }` : `\omit BarNumber`, et `\override BarNumber` avec `font-size`, `font-series`, `font-shape`, `self-alignment-X` et `padding`,
- le numéro d'une mesure là où il n'est pas le suivant du compte : `\set Score.currentBarNumber = #20`,
- un nom du `\header` sur plusieurs lignes : `composer = \markup \right-column { "Franz Schubert" "(1797-1828)" }`, ou `\column` ou `\center-column`,
- les en-têtes et pieds de page (`oddHeaderMarkup`, `oddFooterMarkup`) : des lignes dans une `\column` aussi espacées que le dit son `baseline-skip`, `\pad-markup` pour l'espace autour d'elles, `\hspace` avant une ligne, et `\if \on-first-page`, `\unless \on-first-page` ou `\if \on-last-page`,
- l'aspect des paroles, dans `\context { \Lyrics … }` : `\override LyricText` avec `font-size`, `font-series` et `font-shape`, et `\override VerticalAxisGroup` avec `nonstaff-relatedstaff-spacing.basic-distance` (de la portée au premier couplet), `nonstaff-unrelatedstaff-spacing.padding` (l'espace jusqu'à la portée sous les paroles) et `nonstaff-nonstaff-spacing.minimum-distance` (d'un couplet à l'autre),
- l'endroit où se tient une ligne de nuances et de soufflets, depuis le milieu de la portée : `\once \override DynamicLineSpanner.Y-offset = #-6`, et une nuance déplacée de sa note : `-\tweak extra-offset #'(1.5 . 0)\f`,
- la taille d'une indication de tempo et l'endroit où elle se tient : `\once \override Score.MetronomeMark.font-size` et `extra-offset`,
- la distance entre la clef et les armures, pour toute la partition : `\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`.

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

### Commandes muettes

Là où LilyPond n'a pas d'écriture pour ce dont une page a besoin, les commandes propres à Euterpes le disent : des fonctions sans effet que LilyPond exécute et ignore, et que le graveur d'Euterpes suit ([ADR 12](adr/012-silent-commands.md)). Un fichier qui en appelle une la définit dans un bloc qu'Euterpes écrit après `\version`, entre `% euterpes-commands: begin` et `% euterpes-commands: end`. Sans ce bloc, LilyPond ne pourrait pas exécuter le fichier ; `check` signale donc un avertissement.

| Commande | Dit |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | S'écrit là où commence la première mesure d'une ligne, comme `line-break-system-details` : où commence la barre qui termine chaque mesure de la ligne, en interlignes depuis l'extrémité gauche de ses lignes de portée (après le retrait), un nombre par mesure. Les notes de chaque mesure sont espacées sur sa largeur, et la ligne finit au dernier nombre. |
| `\euterpes-places "x1 x2 \| x3 … xn"` | S'écrit à côté de `\euterpes-bars` : où se tiennent les notes de la ligne, mesure par mesure, avec un signe de barre entre les mesures. Un nombre pour chaque instant de la mesure où quelque chose commence sur n'importe quelle portée : le milieu des têtes de note, ou du silence, dans les mêmes interlignes. Une mesure sans nombre, ou avec un autre compte que celui de ses instants (une mesure à laquelle une note a été ajoutée), est espacée par Euterpes. |
| `\euterpes-space "n"` | S'écrit au premier niveau, entre les partitions et les markups : `n` interlignes de place en plus à cet endroit sur la page d'Euterpes, ou en moins si le nombre est négatif. La page de LilyPond ne bouge pas ; `\vspace` déplace les deux. |

## Deux moteurs de gravure

La portée que vous modifiez vient du moteur de gravure en direct d’Euterpes : rapide, et assez bon pour lire et modifier. Pour la page que vous imprimez, LilyPond grave mieux le même texte. Voir [Gravure avec LilyPond](lilypond.md).

## Sécurité

Le lecteur d’Euterpes n’exécute jamais de code Scheme. LilyPond, lui, le fait quand il grave : ne gravez donc pas une partition de source non fiable sans l’avoir lue. Voir [Confidentialité](privacy.md#safety-of-score-files).