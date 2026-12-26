"""Rotas HTTP para registro, consulta, atualização e exclusão de manutenções."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.schermas.manutencao_schermas import (
    ManutencaoCreate,
    ManutencaoResponse,
    ManutencaoUpdate,
)
from backend.app.security.depends import get_current_user_id
from backend.app.service.manutencao_service import (
    atualizar_manutencao_service,
    busca_manutencoes_moto_data_service,
    busca_manutencoes_moto_service,
    deletar_manutencao_service,
    registra_manutencao_service,
)

router = APIRouter(prefix="/manutencao", tags=["manutencao"])


@router.post("/create", response_model=ManutencaoResponse)
def criar_manutencao(
    manutencao: ManutencaoCreate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Registra uma nova manutenção na moto ativa."""
    return registra_manutencao_service(
        manutencao=manutencao,
        session=db,
        motoboy_id=motoboy_id,
    )


@router.get("/list", response_model=list[ManutencaoResponse])
def listar_manutencoes_moto(
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Lista todas as manutenções da moto ativa."""
    return busca_manutencoes_moto_service(session=db, motoboy_id=motoboy_id)


@router.get("/date", response_model=list[ManutencaoResponse])
def buscar_manutencao_data(
    data: date,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Lista as manutenções da moto ativa na data informada."""
    return busca_manutencoes_moto_data_service(
        session=db,
        motoboy_id=motoboy_id,
        data=data,
    )


@router.patch("/update", response_model=ManutencaoResponse)
def atualizar_manutencao(
    id: int,
    manutencao: ManutencaoUpdate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Atualiza uma manutenção pertencente à moto ativa."""
    return atualizar_manutencao_service(
        id_manutencao=id,
        session=db,
        manutencao_update=manutencao,
        motoboy_id=motoboy_id,
    )


@router.delete("/delete", response_model=ManutencaoResponse)
def deletar_manutencao(
    manutencao_id: int,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Remove uma manutenção e recalcula o hodômetro da moto ativa."""
    return deletar_manutencao_service(
        manutencao_id=manutencao_id,
        session=db,
        motoboy_id=motoboy_id,
    )
