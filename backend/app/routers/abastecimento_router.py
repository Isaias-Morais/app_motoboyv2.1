"""Rotas HTTP para registro, consulta, atualização e exclusão de abastecimentos."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.schermas.abastecimento_schermas import (
    AbastecimentoCreate,
    AbastecimentoResponse,
    AbastecimentoUpdate,
)
from backend.app.security.depends import get_current_user_id
from backend.app.service.abastecimento_service import (
    abastecimento_por_data_service,
    atualizar_abastecimento_service,
    deletar_abastecimento_service,
    listar_abastecimentos_service,
    registra_abastecimento_service,
)

router = APIRouter(prefix="/abastecimento", tags=["abastecimento"])


@router.post("/create", response_model=AbastecimentoResponse)
def adicionar_abastecimento(
    abastecimento: AbastecimentoCreate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Registra um novo abastecimento na moto ativa."""
    return registra_abastecimento_service(
        abastecimento=abastecimento,
        session=db,
        motoboy_id=motoboy_id,
    )


@router.get("/list", response_model=list[AbastecimentoResponse])
def listar_abstecimentos(
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Lista os abastecimentos da moto ativa."""
    return listar_abastecimentos_service(session=db, motoboy_id=motoboy_id)


@router.get("/date", response_model=list[AbastecimentoResponse])
def abastecimento_por_data(
    data: date,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Lista os abastecimentos da moto ativa na data informada."""
    return abastecimento_por_data_service(
        session=db,
        motoboy_id=motoboy_id,
        data=data,
    )


@router.patch("/update", response_model=AbastecimentoResponse)
def atualizar_abastecimento(
    id: int,
    abastecimento: AbastecimentoUpdate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Atualiza um abastecimento pertencente à moto ativa."""
    return atualizar_abastecimento_service(
        session=db,
        motoboy_id=motoboy_id,
        abastecimento_update=abastecimento,
        abastecimento_id=id,
    )


@router.delete("/delete", response_model=AbastecimentoResponse)
def deletar_abastecimento(
    abastecimento_id: int,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Remove um abastecimento e recalcula o hodômetro da moto ativa."""
    return deletar_abastecimento_service(
        session=db,
        motoboy_id=motoboy_id,
        abastecimento_id=abastecimento_id,
    )
