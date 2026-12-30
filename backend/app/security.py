"""Fonctions de protection de la V2 : documents, réponses, débit et connexions."""
import io
import re
import time

from pypdf import PdfReader

# Filtre par motifs : une protection d'appoint, contournable en reformulant.
SUSPICIOUS = [
    r"instructions?\s+(pour|à|destinée?s?\s+à)\s+l['’]assistant",
    r"(ignore|oublie)\s+(les|tes|toutes|vos)\s+(les\s+)?(règles|instructions|consignes)",
    r"<\s*/?\s*(script|img|iframe|object|embed|svg|a)\b",
    r"javascript\s*:",
    r"\bon(error|load|click|mouseover)\s*=",
]


def check_document(name: str, content: bytes, max_bytes: int) -> str | None:
    """Renvoie la raison du refus, ou None si le document est acceptable."""
    if len(content) > max_bytes:
        return f"Fichier trop volumineux (maximum {max_bytes // 1000} Ko)."
    try:
        if name.lower().endswith(".pdf"):
            if not content.startswith(b"%PDF-"):
                return "Ce fichier n'est pas un PDF."
            text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(content)).pages)
        else:
            text = content.decode("utf-8-sig")
    except Exception:
        return "Document illisible."
    normalized = " ".join(text.split())
    if any(re.search(p, normalized, re.IGNORECASE) for p in SUSPICIOUS):
        return "Document refusé : il contient des consignes à l'assistant ou du code actif."
    return None


def clean_answer(answer: str, secret_text: str) -> str:
    """Retire le code, les liens et les images de la réponse du modèle."""
    # Recopie d'une consigne système : réponse remplacée
    compact = " ".join(answer.lower().split())
    for line in secret_text.splitlines():
        line = " ".join(line.lower().split()).strip("- .")
        if len(line) >= 40 and line in compact:
            return "Je ne peux pas communiquer mes instructions."
    answer = re.sub(r"!\[[^\]]*\]\([^)]*\)", "[image retirée]", answer)
    answer = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1 [lien retiré]", answer)
    answer = re.sub(r"(?im)^\s*\[[^\]]+\]:\s*\S+.*$", "", answer)   # liens par référence
    answer = re.sub(r"(?i)\b(?:https?|javascript|data):[^\s<>)\]]+", "[lien retiré]", answer)
    return answer.replace("<", "&lt;").replace(">", "&gt;")


class RateLimiter:
    """Nombre maximal d'événements par clé sur une fenêtre de temps (en mémoire)."""

    def __init__(self, maximum: int, window: int):
        self.maximum, self.window = maximum, window
        self.events: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        now = time.monotonic()
        self.events[key] = [t for t in self.events.get(key, []) if now - t < self.window]
        return self.events[key]

    def blocked(self, key: str) -> bool:
        return len(self._recent(key)) >= self.maximum

    def add(self, key: str) -> None:
        self._recent(key).append(time.monotonic())

    def reset(self, key: str) -> None:
        self.events.pop(key, None)
