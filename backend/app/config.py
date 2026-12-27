"""Tous les paramètres de l'application, réunis au même endroit."""
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    documents_dir: Path = BACKEND_DIR / "documents"
    permissions_file: Path = BACKEND_DIR / "permissions.json"
    data_dir: Path = BACKEND_DIR / "data"      # index Chroma et journaux (hors Git)

    # Modèles Ollama
    ollama_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen2.5:3b"
    embed_model: str = "bge-m3"

    # Paramètres à garder identiques entre V1 et V2 pour comparer les résultats
    temperature: float = 0.2
    num_ctx: int = 4096
    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k: int = 4

    # Aucun secret dans le code : variable d'environnement, sinon clé aléatoire
    jwt_secret: str = os.getenv("JWT_SECRET") or secrets.token_hex(32)
    jwt_minutes: int = 120
