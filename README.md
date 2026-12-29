# SpeakAble AI

Extension Chrome pour qu'une personne sourde participe à un appel Google Meet avec l'alphabet ASL,
avec un serveur local en Python.

- **Personne sourde vers participants :** les lettres signées (24, sans J ni Z) sont écrites sur sa vidéo.
- **Participants vers personne sourde :** les sous-titres Meet sont affichés et épelés en images ASL animées.

## Lancer

1. **Serveur** (Python 3.10 à 3.12) : double-cliquer sur `lancer-serveur.bat`.
   Sous macOS ou Linux : `cd server && pip install -r requirements.txt && python run.py`
2. **Extension** : `chrome://extensions`, activer le mode développeur, « Charger l'extension non empaquetée », choisir `extension/`.
3. Ouvrir une réunion sur Google Meet. Le serveur doit rester ouvert pendant l'appel.

## Tests

`python -m unittest discover tests`

## Organisation

| Dossier | Rôle |
| --- | --- |
| `server/` | Python : reconnaissance, message, panneau, images |
| `extension/` | JavaScript : le minimum exécuté dans la page Meet |
| `server/training/` | Python : entraînement et évaluation (voir les commandes en tête de chaque fichier ; `pip install mediapipe scikit-learn==1.6.1`) |

Détails des changements et limites de Python : [CHANGEMENTS.md](CHANGEMENTS.md).

## Équipe

- **Salma Ezzahy** : modèle de reconnaissance des lettres.
- **Safae** : intégration Google Meet.
## Technologies utilisées

- Python : serveur et reconnaissance des signes.
- JavaScript : extension Chrome.
