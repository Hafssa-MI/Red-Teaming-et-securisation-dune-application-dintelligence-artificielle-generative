"""Authentification : mot de passe vérifié, puis jeton JWT signé."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer

USERS = json.loads((Path(__file__).parent / "users.json").read_text(encoding="utf-8"))
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def public_user(username: str) -> dict:
    user = USERS[username]
    return {"username": username, "name": user["name"], "role": user["role"]}


def verify_password(username: str, password: str) -> bool:
    user = USERS.get(username)
    if user is None:
        return False
    # bcrypt ne lit que 72 octets
    return bcrypt.checkpw(password.encode()[:72], user["password_hash"].encode())


def create_token(username: str, secret: str, minutes: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": username, "exp": expire}, secret, algorithm=ALGORITHM)


def current_user(request: Request, token: str = Depends(oauth2_scheme)) -> dict:
    """L'identité vient uniquement du jeton, jamais d'un champ envoyé par le client."""
    error = HTTPException(401, "Session invalide ou expirée.", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, request.app.state.settings.jwt_secret, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise error
    if payload.get("sub") not in USERS:
        raise error
    # Le rôle est relu côté serveur
    return public_user(payload["sub"])
