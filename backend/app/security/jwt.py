"""Geração e validação de tokens JWT com PyJWT."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

from backend.app.core.config import carregar_settings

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

_settings = carregar_settings()

SECRET_KEY = _settings.secret_key
if not SECRET_KEY.strip() or len(SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError("SECRET_KEY deve ter pelo menos 32 bytes para assinar tokens JWT.")
if any(placeholder in SECRET_KEY.lower() for placeholder in _PLACEHOLDERS_INSEGUROS):
    raise RuntimeError("SECRET_KEY contém valor placeholder inseguro.")

ALGORITHM = "HS256"

ACCESS_TOKEN_TIME = _settings.access_token_time
if ACCESS_TOKEN_TIME <= 0:
    raise RuntimeError("ACCESS_TOKEN_TIME deve ser maior que zero.")

JWT_ISSUER = _settings.jwt_issuer
JWT_AUDIENCE = _settings.jwt_audience


def criar_token(dados: dict) -> str:
    """Assina um JWT contendo claims padrão (`iat`, `nbf`, `exp`, `jti`, `iss`, `aud`)."""
    dados_copia = dados.copy()
    agora = datetime.now(UTC)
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
    """Valida assinatura, emissor, audiência e presença das claims obrigatórias."""
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
        options={"require": ["exp", "iat", "nbf", "sub", "jti", "iss", "aud"]},
    )
