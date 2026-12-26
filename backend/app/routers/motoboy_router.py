"""Rotas HTTP de cadastro, autenticação e gestão do perfil do motoboy."""

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.schermas.moto_scherma import MotoResponse
from backend.app.schermas.motoboy_scherma import (
    MotoboyCreate,
    MotoboyMotoUpdate,
    MotoboyPassUpdate,
    MotoboyResponse,
    MotoboyUpdate,
)
from backend.app.security.depends import get_current_user, get_current_user_id
from backend.app.security.rate_limit import RATE_LIMIT_AUTH, RATE_LIMIT_CREATE, limiter
from backend.app.service.motoboy_service import (
    atualizar_dados_motoboy,
    atualizar_senha_motoboy_service,
    busca_moto_ativa_service,
    definir_moto_ativa_service,
    login_user,
    registrar_motoboy,
)

router = APIRouter(prefix="/Motoboy", tags=["Motoboy"])


@router.post("/create", response_model=MotoboyResponse)
@limiter.limit(RATE_LIMIT_CREATE)
def cria_motoboy(
    request: Request,
    motoboy: MotoboyCreate,
    session: Session = Depends(get_db),
):
    """Cria uma nova conta de motoboy."""
    return registrar_motoboy(session=session, motoboy=motoboy)


@router.post("/auth")
@limiter.limit(RATE_LIMIT_AUTH)
def loginUser(
    request: Request,
    data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Autentica um motoboy e retorna um token Bearer JWT."""
    return login_user(data, session=db)


@router.get("/me", response_model=MotoboyResponse)
def meu_user(user=Depends(get_current_user)):
    """Retorna os dados do motoboy autenticado."""
    return user


@router.patch("/ativa/moto", response_model=MotoboyMotoUpdate)
def definir_moto_ativa(
    moto_id: int,
    motoboy_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Define a moto ativa do motoboy autenticado."""
    return definir_moto_ativa_service(
        session=db,
        motoboy_id=motoboy_id,
        moto_id=moto_id,
    )


@router.get("/busca/moto", response_model=MotoResponse)
def busca_moto_ativa(
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Retorna a moto atualmente ativa do motoboy."""
    return busca_moto_ativa_service(session=db, motoboy_id=motoboy_id)


@router.patch("/atualizar", response_model=MotoboyResponse)
def atualizar_motoboy(
    motoboy: MotoboyUpdate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Atualiza os dados cadastrais do motoboy autenticado."""
    return atualizar_dados_motoboy(
        session=db,
        motoboy_id=motoboy_id,
        motoboy_update=motoboy,
    )


@router.patch("/atualizar_senha", response_model=MotoboyResponse)
def atualizar_senha_motoboy(
    motoboy: MotoboyPassUpdate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Altera a senha do motoboy e revoga tokens emitidos anteriormente."""
    return atualizar_senha_motoboy_service(
        session=db,
        motoboy_id=motoboy_id,
        motoboy_update=motoboy,
    )
