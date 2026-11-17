# Premiers pas

Euterpes est un logiciel de bureau à un stade précoce. Il fonctionne actuellement depuis un environnement Python ; aucun installateur public stable n’est disponible. Enregistrez souvent votre travail et conservez une copie de sauvegarde des partitions.

## Prérequis

- Windows 10 ou ultérieur, 64 bits.
- Python 3.12 ou ultérieur.
- Un périphérique de sortie audio pour la lecture.
- LilyPond 2.24 ou ultérieur est facultatif et nécessaire uniquement pour la gravure/l’aperçu LilyPond. Méfiez-vous des partitions de sources non fiables : les fichiers LilyPond peuvent contenir des expressions Scheme exécutables.

## Lancer depuis les sources

Dans une copie du dépôt, créez un environnement et installez les dépendances déclarées :

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

Pour lancer plutôt les tests, utilisez `.venv\Scripts\python -m pytest`. Les commandes de lint, formatage et vérification des types figurent dans [la configuration de développement](development.md).

## Ouvrir et modifier une partition

Ouvrez un fichier `.ly` avec la commande Open de l’application ou commencez avec la partition de bienvenue fournie. L’éditeur de texte fait autorité : la vue de partition est analysée à partir de ce texte. Modifiez la source ; les constructions LilyPond non prises en charge peuvent être mal représentées dans la vue en direct. Voir [Texte de partition](score-text.md).

Utilisez la barre de transport pour lire, mettre en pause et parcourir la partition. Les commandes du métronome permettent de régler ou de taper un tempo. Le moteur audio dépend du périphérique disponible ; en cas de silence, vérifiez d’abord la sortie Windows sélectionnée et le volume de l’application.

## Limites actuelles

Euterpes est en pré-alpha. La compatibilité se limite au sous-ensemble documenté de l’analyseur. La conversion OCR/OMR, la modification complète du langage LilyPond, la reconnaissance de hauteur par microphone et le mode d’entraînement guidé sont des travaux prévus, et non des fonctions promises dans cette version. La vue de partition en direct ne remplace pas la gravure de qualité éditoriale de LilyPond.
