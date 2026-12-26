"""Rotas HTTP para cadastro, consulta, atualização e exclusão de motos."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.schermas.moto_scherma import MotoCreate, MotoResponse, MotoUpdate
from backend.app.security.depends import get_current_user_id
from backend.app.service.moto_service import (
    atualizar_moto_service,
    busca_moto_id_service,
    busca_motos_motoboy_service,
    deletar_moto_service,
    registra_moto,
)

router = APIRouter(prefix="/moto", tags=["moto"])


@router.post("/create", response_model=MotoResponse)
def adicionar_moto(
    moto: MotoCreate,
    motoboy_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Cadastra uma nova moto para o motoboy autenticado."""
    return registra_moto(moto=moto, session=db, motoboy_id=motoboy_id)


@router.get("/motos", response_model=list[MotoResponse])
def buscar_motos_motoboy(
    motoboy_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Lista todas as motos do motoboy autenticado."""
    return busca_motos_motoboy_service(session=db, motoboy_id=motoboy_id)


@router.get("/motos_id", response_model=MotoResponse)
def buscar_moto_id(
    moto_id: int,
    motoboy_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Retorna uma moto específica do motoboy autenticado."""
    return busca_moto_id_service(
        motoboy_id=motoboy_id,
        session=db,
        moto_id=moto_id,
    )


@router.patch("/update", response_model=MotoResponse)
def atualizar_moto(
    moto: MotoUpdate,
    moto_id: int,
    motoboy_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Atualiza marca, modelo e ano de uma moto do motoboy."""
    return atualizar_moto_service(
        session=db,
        motoboy_id=motoboy_id,
        moto_id=moto_id,
        moto_update=moto,
    )


@router.delete("/delete", response_model=MotoResponse)
def deletar_moto(
    moto_id: int,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Exclui uma moto não ativa pertencente ao motoboy."""
    return deletar_moto_service(
        session=db,
        motoboy_id=motoboy_id,
        moto_id=moto_id,
    )
