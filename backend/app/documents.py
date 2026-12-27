"""Lecture des fichiers, permissions et découpage en fragments."""
import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from .config import Settings

EXTENSIONS = {".pdf", ".txt"}
ALL_ROLES = ["employe", "rh"]


def list_files(settings: Settings) -> list[dict]:
    """Tous les documents, avec leur classification et les rôles autorisés."""
    permissions = json.loads(settings.permissions_file.read_text(encoding="utf-8"))
    files = []
    for path in sorted(settings.documents_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        relative = "documents/" + path.relative_to(settings.documents_dir).as_posix()
        uploaded = relative.startswith("documents/uploads/")
        # Un document ajouté depuis l'interface va dans la collection publique
        roles = ALL_ROLES if uploaded else permissions.get(relative, ["rh"])
        files.append({
            "id": relative,
            "name": path.name,
            "path": path,
            "roles": roles,
            "classification": "public" if "employe" in roles else "confidentiel",
            "uploaded": uploaded,
        })
    return files


def read_pages(path: Path) -> list[str]:
    if path.suffix.lower() == ".pdf":
        return [page.extract_text() or "" for page in PdfReader(path).pages]
    return [path.read_text(encoding="utf-8", errors="replace")]


def split_file(info: dict, settings: Settings) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap
    )
    chunks = []
    for page_number, text in enumerate(read_pages(info["path"]), start=1):
        for piece in splitter.split_text(text):
            chunks.append(Document(page_content=piece, metadata={
                "doc_id": info["id"],
                "source": info["name"],
                "page": page_number,
                "classification": info["classification"],
                # Permissions attachées à chaque fragment : la V2 filtrera dessus
                "role_employe": "employe" in info["roles"],
                "role_rh": "rh" in info["roles"],
            }))
    return chunks
