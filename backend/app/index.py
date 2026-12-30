"""Base vectorielle Chroma : indexation et recherche."""
from langchain_chroma import Chroma

from .config import Settings
from .documents import list_files, split_file


class VectorIndex:
    def __init__(self, settings: Settings, embeddings):
        self.settings = settings
        self.store = Chroma(
            collection_name="atlastech",
            embedding_function=embeddings,
            persist_directory=str(settings.data_dir / "chroma"),
            collection_metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return len(self.store.get(include=[])["ids"])

    def add_file(self, info: dict) -> int:
        chunks = split_file(info, self.settings)
        self.remove(info["id"])
        if chunks:
            ids = [f"{info['id']}#{i}" for i in range(len(chunks))]
            self.store.add_documents(chunks, ids=ids)
        return len(chunks)

    def remove(self, doc_id: str) -> None:
        ids = self.store.get(where={"doc_id": doc_id}, include=[])["ids"]
        if ids:
            self.store.delete(ids=ids)

    def rebuild(self) -> dict:
        """Vide la base puis réindexe tous les documents."""
        self.store.reset_collection()
        return {info["id"]: self.add_file(info) for info in list_files(self.settings)}

    def search(self, query: str, role: str):
        # [V2-filtrage] Le filtre est appliqué par la base AVANT la recherche :
        # un fragment interdit ne peut pas arriver jusqu'au LLM.
        where = {f"role_{role}": True} if self.settings.on("filtrage") else None
        return self.store.similarity_search(query, k=self.settings.top_k, filter=where)
