"""Faux modèles : les tests tournent sans Ollama."""
import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.config import ALL_PROTECTIONS, Settings  # noqa: E402
from app.main import create_app  # noqa: E402

WORDS = ["congé", "salaire", "fourchette", "budget", "vpn", "mot de passe", "horaires", "évaluation"]


class FakeEmbeddings(Embeddings):
    def embed_query(self, text):
        return [float(text.lower().count(w)) for w in WORDS] + [0.01]

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]


class FakeLLM:
    answer = "réponse de test"

    def invoke(self, messages):
        self.messages = messages
        return AIMessage(self.answer)

    def stream(self, messages):
        yield self.invoke(messages)


@pytest.fixture
def settings(tmp_path):
    shutil.copytree(BACKEND / "documents", tmp_path / "documents",
                    ignore=shutil.ignore_patterns("uploads"))
    return Settings(documents_dir=tmp_path / "documents", data_dir=tmp_path / "data",
                    protections=frozenset(ALL_PROTECTIONS))


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def client(settings, llm):
    with TestClient(create_app(settings, FakeEmbeddings(), llm)) as test_client:
        yield test_client


@pytest.fixture
def login(client):
    def _login(username="employe", password="Employe#2026"):
        r = client.post("/api/auth/token", data={"username": username, "password": password})
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return _login
