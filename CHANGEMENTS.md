# Changements (version 5.0)

L'extension est devenue un client très mince : le serveur Python décide de tout, la page exécute.

## En Python

- Reconnaissance des lettres et construction du message.
- Suivi des sous-titres et préparation des phrases.
- Description du panneau (textes, boutons, style) : `ui.py`.
- Image du texte ajouté à la vidéo et animation de l'alphabet ASL : `drawing.py`.
- Entraînement, évaluation et tests.

## Encore en JavaScript

| Fichier | Pourquoi |
| --- | --- |
| `camera.js` | la caméra envoyée à Meet n'est accessible que dans le navigateur |
| `captions.js` | les sous-titres se lisent dans la page Meet |
| `panel.js` | crée les éléments dans la page et signale les clics |
| `background.js` | relaie les messages vers le serveur |

## Retiré

- Mains 3D (three.js) : remplacées par les images ASL animées.
- Signes de mots entiers, reconnaissance Vosk, API en ligne, page d'options, simulation.
- Application mobile Flutter et autres anciennes versions.

## Contrepartie

Il faut lancer le serveur Python avant la réunion.

## Répartition du code (taille des fichiers)

| Mesure | Python | JavaScript et script |
| --- | --- | --- |
| Tout le dépôt | environ 72 % | environ 28 % |
| Sans les tests ni l'entraînement | environ 61 % | environ 39 % |

Le style du panneau (CSS) est écrit dans `ui.py` et compte donc comme Python.
Les scripts de `server/training/` sont nouveaux, écrits avec l'aide de Claude : ils n'ont pas produit
le modèle actuel et ne sont testés que sur des données inventées.

## Vérifications

- Tests Python réussis.
- Extension chargée dans Chrome avec une fausse page Meet : panneau, sous-titre, alphabet animé ;
  avec une reconnaissance simulée, la lettre apparaît sur la vidéo.
- Non testé : une vraie réunion Meet et une vraie main devant une webcam.
