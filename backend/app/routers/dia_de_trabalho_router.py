"""Rotas HTTP para registro, consulta, atualização e exclusão de dias trabalhados."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.schermas.dia_de_trabalho_schermas import (
    DiaDeTrabalhoCreate,
    DiaDeTrabalhoResponse,
    DiaDeTrabalhoUpdate,
)
from backend.app.security.depends import get_current_user_id
from backend.app.service.dia_de_trabalho_service import (
    atualizar_dia_de_trabalho_service,
    deletar_dia_de_trabalho_service,
    dia_de_trabalho_service,
    listar_dia_de_trabalho_service,
    registra_dia_de_trabalho_service,
)

router = APIRouter(prefix="/dia_de_trabalhada", tags=["dia_de_trabalhada"])


@router.post("/create", response_model=DiaDeTrabalhoResponse)
def registrar_dia_de_trabalho(
    dia_de_trabalhado: DiaDeTrabalhoCreate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Registra um novo dia de trabalho para a moto ativa."""
    return registra_dia_de_trabalho_service(
        session=db,
        motoboy_id=motoboy_id,
        dia=dia_de_trabalhado,
    )


@router.get("/list", response_model=list[DiaDeTrabalhoResponse])
def historico_dia_de_trabalho(
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Lista todos os dias trabalhados registrados na moto ativa."""
    return listar_dia_de_trabalho_service(db, motoboy_id)


@router.get("/day_date", response_model=DiaDeTrabalhoResponse)
def buscar_dia_de_trabalho_data(
    data: date,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Retorna o dia trabalhado da moto ativa em uma data específica."""
    return dia_de_trabalho_service(session=db, motoboy_id=motoboy_id, data=data)


@router.patch("/update", response_model=DiaDeTrabalhoResponse)
def atualizar_dia_de_trabalho(
    id: int,
    dia_de_trabalhado_update: DiaDeTrabalhoUpdate,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Atualiza um dia trabalhado e recalcula o hodômetro da moto ativa."""
    return atualizar_dia_de_trabalho_service(
        dia_id=id,
        session=db,
        motoboy_id=motoboy_id,
        atualizacao=dia_de_trabalhado_update,
    )


@router.delete("/delete", response_model=DiaDeTrabalhoResponse)
def deletar_dia_de_trabalho(
    dia_date: date,
    db: Session = Depends(get_db),
    motoboy_id: int = Depends(get_current_user_id),
):
    """Remove o dia trabalhado da data informada e recalcula o hodômetro."""
    return deletar_dia_de_trabalho_service(
        session=db,
        dia=dia_date,
        motoboy_id=motoboy_id,
    )
