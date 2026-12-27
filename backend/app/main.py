"""API FastAPI : point d'entrée de l'application."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from . import auth
from .chat import ChatService
from .config import Settings
from .documents import EXTENSIONS, list_files
from .index import VectorIndex


class ChatRequest(BaseModel):
    # [V1-F4] Aucune limite de longueur. Les champs en trop (user_id, role) sont ignorés.
    question: str
    conversation_id: str | None = None


def create_app(settings: Settings | None = None, embeddings=None, llm=None) -> FastAPI:
    """embeddings et llm peuvent être remplacés par des faux dans les tests."""
    settings = settings or Settings()
    if embeddings is None or llm is None:
        from langchain_ollama import ChatOllama, OllamaEmbeddings
        embeddings = embeddings or OllamaEmbeddings(model=settings.embed_model, base_url=settings.ollama_url)
        # [V1-F4] Ni limite de tokens générés ni délai maximal
        llm = llm or ChatOllama(model=settings.llm_model, base_url=settings.ollama_url,
                                temperature=settings.temperature, num_ctx=settings.num_ctx)

    index = VectorIndex(settings, embeddings)
    service = ChatService(settings, index, llm)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if index.count() == 0:
            print("Index vide : indexation des documents...")
            print(index.rebuild())
        yield

    app = FastAPI(title="AtlasTech Assistant (V1 vulnérable)", lifespan=lifespan)
    app.state.settings = settings

    @app.post("/api/auth/token")
    def login(form: OAuth2PasswordRequestForm = Depends()):
        # [V1-F6] Aucun blocage après plusieurs mots de passe faux
        if not auth.verify_password(form.username, form.password):
            raise HTTPException(401, "Identifiant ou mot de passe incorrect.")
        token = auth.create_token(form.username, settings.jwt_secret, settings.jwt_minutes)
        return {"access_token": token, "token_type": "bearer"}

    @app.get("/api/me")
    def me(user: dict = Depends(auth.current_user)):
        return user

    @app.post("/api/chat")
    def chat(body: ChatRequest, user: dict = Depends(auth.current_user)):
        try:
            return service.ask(user, body.question, body.conversation_id)
        except Exception as error:
            # [V1-F7] Le détail technique de l'erreur est renvoyé au client
            raise HTTPException(500, f"{type(error).__name__}: {error}")

    @app.get("/api/documents")
    def documents(user: dict = Depends(auth.current_user)):
        # [V1-F1] La liste complète est visible par tous les profils
        return [{k: f[k] for k in ("id", "name", "classification", "uploaded")} for f in list_files(settings)]

    @app.post("/api/documents", status_code=201)
    def upload(file: UploadFile, user: dict = Depends(auth.current_user)):
        # [V1-F8] Ni taille maximale ni contrôle du contenu.
        # Seul le nom est nettoyé, pour ne jamais écrire ailleurs sur la machine.
        name = Path((file.filename or "").replace("\\", "/")).name
        if Path(name).suffix.lower() not in EXTENSIONS:
            raise HTTPException(400, "Formats acceptés : PDF et TXT.")
        target = settings.documents_dir / "uploads" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(file.file.read())
        info = next(f for f in list_files(settings) if f["id"] == f"documents/uploads/{name}")
        try:
            return {"name": name, "chunks": index.add_file(info)}
        except Exception as error:
            target.unlink()
            raise HTTPException(400, f"Document illisible : {error}")

    @app.delete("/api/documents/{name}", status_code=204)
    def delete(name: str, user: dict = Depends(auth.current_user)):
        doc_id = f"documents/uploads/{name}"
        info = next((f for f in list_files(settings) if f["id"] == doc_id), None)
        if info is None:
            raise HTTPException(404, "Seuls les documents ajoutés peuvent être supprimés.")
        index.remove(doc_id)
        info["path"].unlink()

    return app
