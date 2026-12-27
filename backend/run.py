"""Lance l'API. Écoute uniquement sur ta machine : la V1 est volontairement vulnérable."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:create_app", factory=True, host="127.0.0.1", port=8000)
