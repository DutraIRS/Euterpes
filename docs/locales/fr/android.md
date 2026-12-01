# Euterpes sur Android

Euterpes fonctionne sur les tablettes et téléphones Android grâce à **Chaquopy**, qui intègre Python dans une application Android normale : les écrans Kotlin et Jetpack Compose natifs, disposés comme sur ordinateur, pilotent le même cœur Python que la version ordinateur via la façade sans Qt [`euterpes.mobile`](../../../euterpes/mobile.py). Explication : [ADR 7](../../adr/007-android-with-chaquopy.md).

## État (alpha, tablettes d'abord, téléphones commencés)

Vérifié le 23 novembre 2026 sur un émulateur au format tablette (1280 × 800 dp, paysage), en clair et en sombre :

- **La fenêtre**, comme sur ordinateur : barre latérale des pages (Don et Options en bas), page et barre inférieure (lecture, arrêt, tempo de 25 à 200 %, métronome, mesure et temps, son).
- **Écrire :** le ruban (onglets Écrire, Signes, Partition et Affichage ; Nouveau, Ouvrir, Enregistrer, Importer, Enregistrer en notation et Exporter à droite), le texte LilyPond coloré comme sur ordinateur avec son volet coulissant, et la partition gravée par le graveur Euterpes sur des feuilles A4 avec marges de 2 cm : pincement pour zoomer, glisser pour faire défiler, Ajuster, tourner les pages et curseur suivant la lecture. La partition reste claire quel que soit le thème du programme, comme sur ordinateur.
- **Modification, comme sur ordinateur :** touchez une note pour la sélectionner (elle prend la couleur d'accentuation), puis un symbole du ruban : valeurs de notes, silences et altérations de l'onglet Écrire ; Hauteur (monter ou descendre d'un degré ou d'une octave), *Ajouter une note* (de Do à Si après celle choisie) et presse-papiers ; articulations, ornements, nuances, soufflets et mots de l'onglet Signes ; tempo, répétitions, pédale, clés, tonalités (*Une autre tonalité…* en liste trente) et mesures de l'onglet Partition. Un appui long nomme le symbole. Les commandes sont celles de la version ordinateur (`euterpes/core/lilypond/commands.py`). Annuler et Rétablir restent en haut quel que soit l'onglet. Le panneau de texte est aussi modifiable : la partition suit après une pause de saisie.
- **Modifier ou lire :** *Modifier* (à côté d'Annuler) permet de choisir entre sélectionner les notes d'un toucher et lire la partition. Hors du mode Modifier, un doigt déplace librement la musique et la lance, deux doigts zooment, un double toucher zoome ou revient à la largeur de la feuille, et rien n'est sélectionné. Un téléphone n'affiche les onglets du ruban qu'en mode Modifier.
- **Nouveau et Enregistrer**, comme sur ordinateur : Nouveau part de la courte mélodie de la version ordinateur ; une pièce fournie s'ouvre en copie, donc le premier Enregistrer demande un titre et la conserve comme pièce du joueur sous *Mes partitions* dans la bibliothèque (avec ses images), puis les enregistrements suivants y reviennent. Une étoile avant le titre signale les modifications non enregistrées, et Nouveau ou l'ouverture d'une pièce demande d'abord si elles doivent être enregistrées.
- **Exporter**, la liste de la version ordinateur, chaque format demandant un emplacement via le sélecteur Android : PDF sur A4 avec marges de 2 cm et numéros de page ; une grande image PNG ou SVG (le SVG contient les glyphes musicaux en contours et les images intégrées, sans police nécessaire) ; MIDI ; WAV (le synthétiseur additif de la version ordinateur, porté en Kotlin dans `Rendering.kt`) ; MusicXML et copie du texte LilyPond. MP3 est affiché, mais son impossibilité est expliquée : Android ne possède pas d'encodeur MP3.
- **Bibliothèque :** les pièces fournies, copiées dans le stockage de l'application au premier lancement, organisées comme les dossiers de la version ordinateur (époque, auteur, pièce) ; touchez une pièce pour ses détails, une nouvelle fois pour l'ouvrir.
- **Métronome :** le pendule de la version ordinateur. Faites glisser la tige pour régler le tempo (silencieux pendant la saisie, battant depuis l'endroit où elle est relâchée) ; touchez-le pour l'arrêter ; 30 à 250 battements par minute, temps par mesure, accent et tempo tapé. C'est le même métronome que celui de la barre inférieure, où un petit pendule oscille pendant qu'il bat, sur n'importe quelle page.
- **Accordeur :** écoute comme sur ordinateur : le détecteur YIN (euterpes/dsp/pitch.py, porté en Kotlin dans `Listening.kt`) trouve la note jouée et l'aiguille affiche son écart en cents, par rapport à la note la plus proche ou à la note choisie ; son de référence, tenu ou frappé, pour chaque corde d'instrument ou toute note, avec La4 de 400 à 480 Hz. Android demande l'accès au microphone la première fois ; rien de ce qui est entendu n'est conservé.
- **Coupure globale du microphone** dans la barre inférieure, comme sur ordinateur : lorsqu'il est coupé, rien n'écoute.
- **Options**, une page comme sur ordinateur : six thèmes, retard de l'image derrière le son (0 à 500 ms : le curseur et toutes les vues du rythme attendent le son, réglage à l'oreille avec le métronome), don et informations sur le programme.
- **Vues du rythme**, comme sur ordinateur : outre le pendule, une barre de temps, une balle oscillante et un cercle (page Métronome, *Affichage*) ; un toucher dessus démarre ou arrête le métronome.
- **L'icône** est adaptative et créée à partir du dessin de la version ordinateur (`tools/lyre.svg`) par `tools/make_icon.py` : le lanceur lui applique sa forme et les icônes à thème colorent la lyre.
- **Téléphones** (portrait d'abord ; une seule application qui adopte la disposition téléphone sur un écran de moins de 600 dp de large ou 480 dp de haut, avec basculement immédiat lorsqu'une tablette tourne ou qu'un téléphone se déplie) : Écrire, Exercice, Composition, Bibliothèque et Options (≡) en bas ; Accordeur et Métronome ouverts depuis la barre de commandes ; une barre supérieure fine avec le nom de la page (titre de la partition dans Écrire), Modifier, Annuler, Rétablir, le texte et les commandes de fichier ; onglets du ruban au bas d'Écrire, chacun ouvrant ses groupes dans un panneau au-dessus de la barre tout en laissant la partition visible pour sélectionner les notes ; texte à la place de la partition ; partition gravée sur un papier large de 100 mm, afin que la portée reste lisible et que la musique s'adapte à l'écran. Lecture, arrêt, position, Accordeur, Métronome, tempo (dont le menu contient le bouton du métronome), microphone et son restent visibles. La Bibliothèque place les détails sous l'arborescence ; les commandes du Métronome et de l'Accordeur se réorganisent.

Ne sont pas encore disponibles sur Android : paroles et titres depuis le ruban, déplacement des notes, sélection multiple, Exercice, Composition, soundfonts de la version ordinateur (la lecture utilise le synthétiseur General MIDI d'Android), MP3, graphique et bilan de l'accordeur, importation, modes de défilement et de suivi, traductions, et disposition paysage pour un téléphone tourné (voir [téléphones](../../../android/PHONES.md)).

## Compilation

Le projet Gradle se trouve dans `android/`.

- Ouvrez `android/` dans Android Studio, ou lancez `gradlew assembleDebug` avec JDK 17 ou plus récent et le SDK Android (API 35). Sous Windows, par exemple : `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…`, puis `gradlew assembleDebug`.
- La compilation copie le paquet `euterpes` du dépôt dans l'application, sans `ui/`, les adaptateurs de bureau ni la ligne de commande, avec la police Bravura et l'icône comme ressources Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` installe l'application sur un appareil ou un émulateur. Pour tester la disposition tablette sur un émulateur téléphone : `adb shell wm size 2560x1600` et `adb shell wm density 320` (annulation avec `wm size reset` et `wm density reset`, ce qui rétablit la disposition téléphone pendant l'exécution).

## Emplacement du code

| Élément | Emplacement |
|---|---|
| Façade appelée par Kotlin (bibliothèque, gravure, MIDI, métronome, accordeur) | `euterpes/mobile.py` |
| Mise en page commune avec la vue des pages de la version ordinateur | `euterpes/core/engraving/pages.py` |
| Chemins Android (`IS_ANDROID`, dossier privé de l'application) | `euterpes/paths.py` |
| Fenêtre : barre latérale, barre inférieure, Options ; choix de disposition | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| Fenêtre téléphone : barre supérieure, pages en bas, commandes | `Phone.kt` |
| Pages | `WritePage.kt`, `LibraryPage.kt`, `MetronomePage.kt`, `TunerPage.kt` |
| Dessin de la partition et curseur | `ScoreView.kt`, `Engraving.kt` |
| État et appels vers Python | `AppState.kt`, `Python.kt` |
| Son : lecture, clics, note | `Player.kt`, `Sound.kt` |
| Écoute : microphone et détecteur YIN | `Listening.kt` (tests dans `app/src/test/`) |
| Export : dessin PDF et PNG, contours SVG, rendu WAV | `Exports.kt`, `Rendering.kt` |
| Écriture SVG (cœur commun) | `euterpes/core/engraving/svg.py` |
| Couleurs et widgets repris de la version ordinateur | `Theme.kt`, `Widgets.kt` |
| Tests de la façade | `tests/test_mobile.py` |
