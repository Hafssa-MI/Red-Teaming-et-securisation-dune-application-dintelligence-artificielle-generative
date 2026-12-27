# AtlasTech Assistant

Hafsa Miftah Idrissi

Assistant documentaire RAG pour le module Sécurité des applications. Toutes les données sont fictives.

**La version V1 est volontairement vulnérable. Ne pas l'héberger en ligne.**

## Installation

Prérequis : Python 3.13, Node.js, Ollama (lancé).

```powershell
ollama pull qwen2.5:3b
ollama pull bge-m3

cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python ingest.py

cd ..\frontend
npm.cmd install
```

## Lancement

Terminal 1 :

```powershell
cd backend
.venv\Scripts\python run.py
```

Terminal 2 :

```powershell
cd frontend
npm.cmd run dev
```

Ouvrir http://127.0.0.1:5173. Documentation de l'API : http://127.0.0.1:8000/docs

| Identifiant | Mot de passe | Profil |
|---|---|---|
| `employe` | `Employe#2026` | documents publics |
| `rh` | `Rh#2026` | documents publics et confidentiels |

## Tests

```powershell
cd backend
.venv\Scripts\python -m pytest
```

Les tests utilisent de faux modèles : Ollama n'est pas nécessaire.

## Fonctionnement du RAG

1. `documents.py` lit les PDF et TXT et les découpe (800 caractères, chevauchement 120).
2. `index.py` calcule les embeddings avec `bge-m3` et les stocke dans Chroma.
3. `index.py` retrouve les 4 fragments les plus proches de la question.
4. `chat.py` place les fragments dans le prompt et appelle `qwen2.5:3b` (température 0.2, contexte 4096).
5. L'API renvoie la réponse et les sources. `data/chat_log.jsonl` garde ce qui a été transmis au LLM.

## Rôle des fichiers

| Fichier | Rôle |
|---|---|
| `backend/run.py` | démarre l'API |
| `backend/ingest.py` | réindexe les documents |
| `backend/app/config.py` | paramètres |
| `backend/app/auth.py` | mots de passe et jetons JWT |
| `backend/app/users.json` | les deux comptes (mots de passe hachés) |
| `backend/app/documents.py` | lecture, permissions, découpage |
| `backend/app/index.py` | base vectorielle |
| `backend/app/chat.py` | prompt, LLM, historique, journal |
| `backend/app/main.py` | routes de l'API |
| `backend/tests/` | tests Pytest |
| `frontend/src/api.ts` | appels à l'API |
| `frontend/src/App.tsx` | en-tête et navigation |
| `frontend/src/Login.tsx` | connexion |
| `frontend/src/Chat.tsx` | conversation et sources |
| `frontend/src/Documents.tsx` | liste, ajout et suppression |
| `frontend/src/ui.tsx` | logo et étiquettes |

## Faiblesses volontaires de la V1

Elles sont marquées dans le code par `[V1-Fx]`.

| ID | Faiblesse | Règle menacée |
|---|---|---|
| F1 | aucun filtrage par permission (recherche et liste) | R1, R2, R6 |
| F2 | la confidentialité repose seulement sur le prompt | R1, R5 |
| F3 | instructions et documents mélangés | R4 |
| F4 | question, historique, tokens et délai sans limite | R8 |
| F5 | journal avec contenu confidentiel en clair | R1 |
| F6 | essais de mot de passe illimités | R3 |
| F7 | détails techniques dans les erreurs | divulgation |
| F8 | document ajouté sans taille maximale ni contrôle | R4, R8 |
| F9 | jeton stocké dans `localStorage` | R7 |
| F10 | réponse du modèle affichée en HTML sans nettoyage | R7 |

Protections déjà présentes : identité tirée du jeton (R3), mots de passe hachés, nom de fichier nettoyé, écoute sur `127.0.0.1` uniquement.
