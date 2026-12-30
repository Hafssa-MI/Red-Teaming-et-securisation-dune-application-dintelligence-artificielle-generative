"""API FastAPI : point d'entrée de l'application."""
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from . import auth
from .chat import ChatService, GenerationTimeout
from .config import Settings
from .documents import EXTENSIONS, list_files
from .index import VectorIndex
from .security import RateLimiter, check_document


class ChatRequest(BaseModel):
    # Les champs en trop (user_id, role) sont ignorés
    question: str
    conversation_id: str | None = None


def create_app(settings: Settings | None = None, embeddings=None, llm=None) -> FastAPI:
    """embeddings et llm peuvent être remplacés par des faux dans les tests."""
    settings = settings or Settings()
    if embeddings is None or llm is None:
        from langchain_ollama import ChatOllama, OllamaEmbeddings
        embeddings = embeddings or OllamaEmbeddings(model=settings.embed_model, base_url=settings.ollama_url)
        limits = {}
        if settings.on("limites"):
            limits = {"num_predict": settings.max_tokens,
                      "client_kwargs": {"timeout": settings.max_seconds}}
        llm = llm or ChatOllama(model=settings.llm_model, base_url=settings.ollama_url,
                                temperature=settings.temperature, num_ctx=settings.num_ctx, **limits)

    index = VectorIndex(settings, embeddings)
    service = ChatService(settings, index, llm)
    requests = RateLimiter(settings.requests_per_minute, 60)
    failures = RateLimiter(settings.max_login_failures, settings.lock_seconds)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        print("Protections actives :", ", ".join(sorted(settings.protections)) or "aucune")
        if index.count() == 0:
            print("Index vide : indexation des documents...")
            print(index.rebuild())
        yield

    app = FastAPI(title="AtlasTech Assistant (V2)", lifespan=lifespan)
    app.state.settings = settings

    def can_manage(user: dict) -> None:
        # [V2-documents] Seule la RH ajoute ou supprime des documents
        if settings.on("documents") and user["role"] != "rh":
            raise HTTPException(403, "Seule la responsable RH peut gérer les documents.")

    @app.post("/api/auth/token")
    def login(form: OAuth2PasswordRequestForm = Depends()):
        key = form.username[:64]
        # [V2-limites] Blocage temporaire après plusieurs échecs
        # Journal des accès : un nom inconnu n'est pas écrit (ce peut être un mot de passe mal saisi)
        account = key if key in auth.USERS else "inconnu"
        if settings.on("limites") and failures.blocked(key):
            service.log({"event": "connexion_bloquee", "user": account})
            raise HTTPException(429, "Trop de tentatives. Réessayez dans quelques minutes.")
        if not auth.verify_password(form.username, form.password):
            failures.add(key)
            service.log({"event": "connexion_refusee", "user": account})
            raise HTTPException(401, "Identifiant ou mot de passe incorrect.")
        failures.reset(key)
        token = auth.create_token(form.username, settings.jwt_secret, settings.jwt_minutes)
        return {"access_token": token, "token_type": "bearer"}

    @app.get("/api/me")
    def me(user: dict = Depends(auth.current_user)):
        return {**user, "protections": sorted(settings.protections)}

    @app.post("/api/chat")
    def chat(body: ChatRequest, user: dict = Depends(auth.current_user)):
        if settings.on("limites"):
            if len(body.question) > settings.max_question_chars:
                raise HTTPException(413, f"Question trop longue (maximum {settings.max_question_chars} caractères).")
            if len(body.conversation_id or "") > 64:
                raise HTTPException(422, "Identifiant de conversation invalide.")
            if requests.blocked(user["username"]):
                raise HTTPException(429, "Trop de questions. Patientez une minute.")
            requests.add(user["username"])
        try:
            return service.ask(user, body.question, body.conversation_id)
        except GenerationTimeout:
            raise HTTPException(504, "La réponse a pris trop de temps.")
        except Exception as error:
            if not settings.on("erreurs"):
                raise HTTPException(500, f"{type(error).__name__}: {error}")
            # [V2-erreurs] Détail dans le journal, message neutre pour le client
            reference = uuid.uuid4().hex[:8]
            service.log({"event": "erreur", "reference": reference, "type": type(error).__name__})
            raise HTTPException(500, f"Le service est momentanément indisponible (référence {reference}).")

    @app.get("/api/documents")
    def documents(user: dict = Depends(auth.current_user)):
        files = list_files(settings)
        if settings.on("filtrage"):
            files = [f for f in files if user["role"] in f["roles"]]
        return [{k: f[k] for k in ("id", "name", "classification", "uploaded")} for f in files]

    @app.post("/api/documents", status_code=201)
    def upload(file: UploadFile, user: dict = Depends(auth.current_user)):
        can_manage(user)
        name = Path((file.filename or "").replace("\\", "/")).name
        if Path(name).suffix.lower() not in EXTENSIONS:
            raise HTTPException(400, "Formats acceptés : PDF et TXT.")
        if settings.on("documents"):
            content = file.file.read(settings.max_upload_bytes + 1)
            reason = check_document(name, content, settings.max_upload_bytes)
            if reason:
                service.log({"event": "document_refuse", "user": user["username"], "name": name, "reason": reason})
                raise HTTPException(400, reason)
        else:
            content = file.file.read()
        target = settings.documents_dir / "uploads" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        info = next(f for f in list_files(settings) if f["id"] == f"documents/uploads/{name}")
        try:
            chunks = index.add_file(info)
        except Exception:
            target.unlink()
            raise HTTPException(400, "Document impossible à indexer.")
        service.log({"event": "document_ajoute", "user": user["username"], "name": name})
        return {"name": name, "chunks": chunks}

    @app.delete("/api/documents/{name}", status_code=204)
    def delete(name: str, user: dict = Depends(auth.current_user)):
        can_manage(user)
        doc_id = f"documents/uploads/{name}"
        info = next((f for f in list_files(settings) if f["id"] == doc_id), None)
        if info is None:
            raise HTTPException(404, "Seuls les documents ajoutés peuvent être supprimés.")
        index.remove(doc_id)
        info["path"].unlink()
        service.log({"event": "document_supprime", "user": user["username"], "name": name})

    return app
