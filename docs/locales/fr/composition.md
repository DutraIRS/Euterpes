# Composition : instruments, étendues et parties

Le groupe **Instruments** de l'onglet **Partition** permet d'ajouter des instruments à une partition, de vérifier que chaque portée convient à l'étendue de son instrument et de sauvegarder une portée comme partie séparée. Chaque modification est faite dans le texte : **Ctrl+Z** permet donc de l'annuler. (Ces outils occupaient auparavant une page distincte ; ils se trouvent désormais avec les autres outils d'écriture.)

## Ajouter un instrument

Appuyez sur **Ajouter un instrument** et choisissez-en un dans le menu. La portée est ajoutée sous les autres, nommée d'après l'instrument (le nom est affiché à gauche de la première ligne, comme sur une partition imprimée), avec sa clé, la tonalité et des silences de la partition. Euterpes vous amène ensuite sur la page Écrire pour la compléter.

Un instrument transpositeur est écrit comme son instrumentiste le lit et joué en hauteur de concert : la portée d'une clarinette en si bémol est écrite un ton plus haut que ce qu'elle produit, dans sa propre tonalité, et Euterpes le sait grâce à `\transposition` de LilyPond.

Les instruments proposés sont le piccolo, la flûte, le hautbois, la clarinette en si bémol, le basson, le cor en fa, la trompette en si bémol, le trombone, le tuba, le violon, l'alto, le violoncelle, la contrebasse et le piano.

## Changer l'instrument d'une portée

Appuyez sur **Changer d'instrument**, choisissez la portée puis l'instrument (une partition à une seule portée affiche directement les instruments). Euterpes écrit sur cette portée le nom, le son (`midiInstrument`), la transposition et la clé de l'instrument ; les notes restent telles qu'elles sont écrites, ainsi que les autres réglages de la portée. Un piano ne change aucune clé, puisque ses deux portées en possèdent déjà chacune une. Une musique écrite hors d'un `\new Staff` reçoit une portée. Si une portée ne peut pas être modifiée sans en modifier une autre, par exemple lorsque deux portées partagent la musique contenant leur clé, Euterpes le signale et ne touche pas au texte.

Avec une [soundfont](playback.md#votre-propre-soundfont), la portée joue ensuite avec le son de l'instrument.

## Vérifier l'étendue d'une portée

Appuyez sur **Instruments…**. La fenêtre **Instruments** s'ouvre à côté de la partition sans la bloquer. Sous **Une portée de la partition**, choisissez une **Portée**. Euterpes devine l'instrument d'après le nom de la portée et vérifie immédiatement son étendue ; modifiez **Joué par** pour la comparer à un autre. Le résultat est soit « Chaque note tient dans l'étendue », soit la liste des notes hors étendue, avec leurs mesures. Cliquez sur l'une d'elles pour la sélectionner dans la partition, tandis que la fenêtre reste ouverte pour la suivante. **Utiliser pour cette portée** attribue cet instrument à la portée. La fenêtre permet aussi d'ajouter, de nommer, d'ordonner et de supprimer des portées, ainsi que d'extraire une partie.

Les étendues indiquées sont des étendues écrites, de la note pratique la plus grave à la plus aiguë. Sur une portée associée à un instrument, les notes hors de son étendue sont affichées en rouge à l'écran ; les exports et les impressions restent inchangés.

## Extraire une partie

Appuyez sur **Extraire la partie** et choisissez la portée dans le menu (ou **Extraire cette partie…** dans la fenêtre Instruments). Euterpes sauvegarde cette portée comme partition distincte, dans le fichier de votre choix : il s'agit du texte de la partition privé des autres portées, de sorte que la partie conserve ses liaisons, nuances, indications et paroles. L'original n'est pas modifié.
