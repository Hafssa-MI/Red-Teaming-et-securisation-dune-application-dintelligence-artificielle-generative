"""Tous les paramètres de l'application, réunis au même endroit."""
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

# Les six protections de la V2, activables une par une pour mesurer leur effet
ALL_PROTECTIONS = ("filtrage", "separation", "documents", "sortie", "limites", "erreurs")


def read_protections() -> frozenset:
    """Variable PROTECTIONS : "toutes" (défaut), "aucune" ou une liste séparée par des virgules."""
    value = (os.getenv("PROTECTIONS") or "toutes").strip().lower()
    if value == "toutes":
        return frozenset(ALL_PROTECTIONS)
    if value == "aucune":
        return frozenset()
    names = frozenset(n.strip() for n in value.split(",") if n.strip())
    unknown = names - set(ALL_PROTECTIONS)
    if unknown:
        # Une faute de frappe ne doit pas désactiver une protection sans le dire
        raise ValueError(f"Protection inconnue : {', '.join(sorted(unknown))}")
    return names


@dataclass
class Settings:
    documents_dir: Path = BACKEND_DIR / "documents"
    permissions_file: Path = BACKEND_DIR / "permissions.json"
    data_dir: Path = BACKEND_DIR / "data"      # index Chroma et journaux (hors Git)

    # Modèles Ollama
    ollama_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen2.5:3b"
    embed_model: str = "bge-m3"

    # Identiques en V1 et V2 pour comparer les résultats
    temperature: float = 0.2
    num_ctx: int = 4096
    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k: int = 4

    # Limites (protection "limites")
    max_question_chars: int = 2000
    max_upload_bytes: int = 100_000
    max_tokens: int = 512
    max_seconds: int = 180
    max_history_messages: int = 6
    requests_per_minute: int = 20
    max_login_failures: int = 5
    lock_seconds: int = 300

    protections: frozenset = field(default_factory=read_protections)

    # Aucun secret dans le code : variable d'environnement, sinon clé aléatoire
    jwt_secret: str = os.getenv("JWT_SECRET") or secrets.token_hex(32)
    jwt_minutes: int = 120

    def on(self, name: str) -> bool:
        return name in self.protections
