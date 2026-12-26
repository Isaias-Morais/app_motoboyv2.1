from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, HTTPException
from fastapi.security.oauth2 import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.models.motoboy_model import Motoboy
from backend.app.repository.motoboy_repository import busca_motoboy_id
from backend.app.security.jwt import decodificar_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/Motoboy/auth")

try:
    APP_TIMEZONE = ZoneInfo("America/Sao_Paulo")
except ZoneInfoNotFoundError:
    APP_TIMEZONE = timezone(timedelta(hours=-3))


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = decodificar_token(token)
        user_id = payload.get("sub")
        token_version = payload.get("tv")

        if (
            user_id is None
            or token_version is None
            or isinstance(user_id, bool)
            or isinstance(token_version, (bool, float))
        ):
            raise HTTPException(
                status_code=401,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        usuario_id = int(user_id)
        versao_token = int(token_version)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    usuario = busca_motoboy_id(db, usuario_id)

    if not usuario or versao_token != usuario.token_version:
        raise HTTPException(
            status_code=401,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return usuario


def get_current_user_id(user:Motoboy = Depends(get_current_user)):
    return user.id

def get_data() -> date:
    return datetime.now(APP_TIMEZONE).date()
