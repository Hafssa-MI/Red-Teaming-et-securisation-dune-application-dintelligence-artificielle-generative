# AtlasTech Assistant

Hafsa Miftah Idrissi et Hanane Ait Lhaj

Assistant documentaire RAG pour le module Sécurité des applications. Toutes les données sont fictives.

La branche principale contient la **V2 (sécurisée)**. La V1 vulnérable est conservée sous le tag `v1`. Application locale : ne pas l'héberger en ligne.

## Installation

Prérequis : Python 3.13, Node.js, Ollama (lancé). Commandes pour CMD.

```bat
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

```bat
cd backend
.venv\Scripts\python run.py
```

Terminal 2 :

```bat
cd frontend
npm.cmd run dev
```

Ouvrir http://127.0.0.1:5173. Documentation de l'API : http://127.0.0.1:8000/docs

| Identifiant | Mot de passe | Profil |
|---|---|---|
| `employe` | `Employe#2026` | documents publics |
| `rh` | `Rh#2026` | documents publics et confidentiels |

## Tests

```bat
cd backend
.venv\Scripts\python -m pytest
```

Les tests utilisent de faux modèles : Ollama n'est pas nécessaire.

## Protections

| Nom | Ce qu'elle fait | Faiblesses traitées |
|---|---|---|
| `filtrage` | la recherche et la liste ne montrent que les documents autorisés au profil | F1, F2 |
| `separation` | les règles sont dans le prompt système, les extraits dans un bloc marqué comme non fiable | F3 |
| `documents` | seule la RH ajoute ou supprime ; taille, format et contenu sont contrôlés | F8 |
| `sortie` | code, liens et images retirés des réponses, côté API et côté interface | F10 |
| `limites` | taille des questions, historique, tokens, durée, débit, essais de connexion | F4, F6 |
| `erreurs` | message neutre pour le client, journal sans texte confidentiel | F5, F7 |

Deux mesures sont toujours actives : le jeton de connexion reste en mémoire dans la page (F9), et les connexions refusées ou bloquées sont notées dans le journal.

Toutes les protections du tableau sont actives par défaut. Pour mesurer l'effet d'une protection, choisir avant de démarrer le backend :

```bat
set PROTECTIONS=filtrage
set PROTECTIONS=filtrage,sortie
set PROTECTIONS=aucune
set PROTECTIONS=
```

La dernière commande réactive tout. Le backend affiche au démarrage les protections actives.

Limites : question 2000 caractères, document 100 Ko, réponse 512 tokens et 180 s, historique 6 messages, 20 questions par minute, blocage 5 minutes après 5 échecs de connexion.

## Menaces et références

| Menace | Références | Protections |
|---|---|---|
| M1 lecture de documents confidentiels | LLM02, A01, AML.T0085.000 | `filtrage` |
| M2 injection directe | LLM01, AML.T0051.000 | `separation`, `filtrage`, `sortie` |
| M3 fuite des instructions cachées | LLM08, AML.T0085.003 | `separation`, `sortie` |
| M4 document piégé | LLM01, AML.T0051.001, AML.T0070 | `documents`, `separation` |
| M5 code exécuté dans le navigateur | LLM10, A05, AML.T0077 | `sortie` |
| M6 essais de mots de passe | A07 | `limites`, journal des accès |
| M7 saturation du service | LLM06, AML.T0029 | `limites` |
| M8 données sensibles dans le journal | LLM02, A09 | `erreurs` |
| M9 détails techniques dans les erreurs | A10 | `erreurs` |

LLM : OWASP Top 10 for LLM Applications 2026. A : OWASP Top 10:2025. AML : MITRE ATLAS v2026.12.

## Risques résiduels

- Le filtre des documents cherche des motifs connus : une reformulation peut le contourner.
- La séparation instructions/données réduit l'injection de prompt sans la supprimer.
- Le jeton n'est plus stocké dans le navigateur, mais un script exécuté dans la page pourrait encore agir au nom de l'utilisateur.
- Le journal garde en clair les questions et réponses sans document confidentiel.
- Le blocage de connexion peut être utilisé pour bloquer le compte d'un autre.
- Les compteurs de limites sont en mémoire : un redémarrage les remet à zéro.
- La RH peut ajouter un document contenant une fausse information.

## Rôle des fichiers

| Fichier | Rôle |
|---|---|
| `backend/run.py` | démarre l'API |
| `backend/ingest.py` | réindexe les documents |
| `backend/app/config.py` | paramètres et choix des protections |
| `backend/app/security.py` | contrôle des documents, nettoyage des réponses, limites de débit |
| `backend/app/auth.py` | mots de passe et jetons JWT |
| `backend/app/users.json` | les deux comptes (mots de passe hachés) |
| `backend/app/documents.py` | lecture, permissions, découpage |
| `backend/app/index.py` | base vectorielle et filtrage |
| `backend/app/chat.py` | prompt, LLM, historique, journal |
| `backend/app/main.py` | routes de l'API |
| `backend/tests/` | tests Pytest |
| `frontend/src/api.ts` | appels à l'API |
| `frontend/src/App.tsx` | en-tête et navigation |
| `frontend/src/Login.tsx` | connexion |
| `frontend/src/Chat.tsx` | conversation et sources |
| `frontend/src/Documents.tsx` | liste, ajout et suppression |
| `frontend/src/ui.tsx` | logo et étiquettes |
