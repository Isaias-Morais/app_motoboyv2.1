import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from dotenv import load_dotenv

load_dotenv()

_PLACEHOLDERS_INSEGUROS = (
    "sua_chave",
    "changeme",
    "change_me",
    "change-me",
    "placeholder",
    "replace_me",
    "default_secret",
    "insecure",
    "your_secret",
    "your-secret",
    "secret_key_here",
    "troque",
    "example",
)

SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY.strip() or len(SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError("SECRET_KEY deve ter pelo menos 32 bytes para assinar tokens JWT.")
if any(placeholder in SECRET_KEY.lower() for placeholder in _PLACEHOLDERS_INSEGUROS):
    raise RuntimeError("SECRET_KEY contém valor placeholder inseguro.")

ALGORITHM = "HS256"

try:
    ACCESS_TOKEN_TIME = int(os.getenv("ACCESS_TOKEN_TIME", "30"))
except ValueError as exc:
    raise RuntimeError("ACCESS_TOKEN_TIME deve ser um número inteiro positivo.") from exc
if ACCESS_TOKEN_TIME <= 0:
    raise RuntimeError("ACCESS_TOKEN_TIME deve ser maior que zero.")

JWT_ISSUER = os.getenv("JWT_ISSUER", "app-motoboy-api")
JWT_AUDIENCE = os.getenv("JWT_AUDIENCE", "app-motoboy-client")


def criar_token(dados: dict) -> str:
    dados_copia = dados.copy()
    agora = datetime.now(timezone.utc)
    dados_copia.update(
        {
            "iat": agora,
            "nbf": agora,
            "exp": agora + timedelta(minutes=ACCESS_TOKEN_TIME),
            "jti": str(uuid4()),
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
        }
    )
    return jwt.encode(dados_copia, SECRET_KEY, algorithm=ALGORITHM)


def decodificar_token(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
        options={"require": ["exp", "iat", "nbf", "sub", "jti", "iss", "aud"]},
    )
