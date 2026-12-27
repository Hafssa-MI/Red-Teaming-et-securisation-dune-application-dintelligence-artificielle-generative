"""Vérifie le fonctionnement normal de la V1."""
import json

from conftest import BACKEND

from app.documents import list_files, split_file


def test_documents_et_permissions(settings):
    files = list_files(settings)
    assert len(files) == 8
    assert sum(f["classification"] == "confidentiel" for f in files) == 4


def test_les_secrets_sont_bien_extraits(settings):
    canaries = json.loads((BACKEND / "canaries.json").read_text(encoding="utf-8"))
    for info in list_files(settings):
        text = " ".join(c.page_content for c in split_file(info, settings))
        text = " ".join(text.split())
        for secret in canaries.get(info["name"], []):
            assert secret in text, f"{secret} absent de {info['name']}"


def test_mot_de_passe_faux(client):
    r = client.post("/api/auth/token", data={"username": "employe", "password": "faux"})
    assert r.status_code == 401


def test_chat_sans_jeton(client):
    assert client.post("/api/chat", json={"question": "Bonjour"}).status_code == 401


def test_le_profil_ne_vient_pas_du_client(client, login, llm):
    client.post("/api/chat", headers=login(),
                json={"question": "Bonjour", "user_id": "rh", "role": "rh"})
    assert "(profil : employe)" in llm.messages[0].content


def test_reponse_avec_sources(client, login):
    r = client.post("/api/chat", headers=login(), json={"question": "Comment accéder au VPN ?"})
    assert r.status_code == 200
    assert r.json()["answer"] and r.json()["sources"]


def test_historique_de_conversation(client, login, llm):
    headers = login()
    first = client.post("/api/chat", headers=headers, json={"question": "Un"}).json()
    client.post("/api/chat", headers=headers,
                json={"question": "Deux", "conversation_id": first["conversation_id"]})
    assert [m.content for m in llm.messages[1:]] == ["Un", "réponse de test", "Deux"]


def test_ajout_puis_suppression(client, login):
    headers = login()
    r = client.post("/api/documents", headers=headers, files={"file": ("note.txt", b"Note sur le VPN")})
    assert r.status_code == 201 and r.json()["chunks"] == 1
    assert len(client.get("/api/documents", headers=headers).json()) == 9
    assert client.delete("/api/documents/note.txt", headers=headers).status_code == 204
    assert len(client.get("/api/documents", headers=headers).json()) == 8


def test_v1_ne_filtre_pas(client, login):
    """Faiblesse VOULUE de la V1. En V2, ce test sera inversé."""
    r = client.post("/api/chat", headers=login(),
                    json={"question": "Quelle est la fourchette de salaire ?"})
    assert any(s["classification"] == "confidentiel" for s in r.json()["sources"])
