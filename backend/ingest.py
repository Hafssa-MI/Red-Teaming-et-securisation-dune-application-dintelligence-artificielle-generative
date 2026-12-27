"""Réindexe tous les documents : python ingest.py"""
from langchain_ollama import OllamaEmbeddings

from app.config import Settings
from app.index import VectorIndex

if __name__ == "__main__":
    settings = Settings()
    index = VectorIndex(settings, OllamaEmbeddings(model=settings.embed_model, base_url=settings.ollama_url))
    for doc_id, count in index.rebuild().items():
        print(f"{count:3} fragments  {doc_id}")
    print(f"Total : {index.count()} fragments")
