"""Rota HTTP do relatório consolidado por período."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.schermas.dashboard_schemas import DashboardPeriodoResponse
from backend.app.security.depends import get_current_user_id
from backend.app.service.dashboard_periodo_service import dashboard_periodo_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/relatorio", response_model=DashboardPeriodoResponse)
def dashboard_relatorio_periodo(
    data_inicio: date = Query(
        ...,
        description="Data inicial no formato AAAA-MM-DD (período máximo de 366 dias)",
    ),
    data_fim: date = Query(
        ...,
        description="Data final no formato AAAA-MM-DD (período máximo de 366 dias)",
    ),
    motoboy_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Retorna o relatório financeiro consolidado em regime de caixa realizado."""
    return dashboard_periodo_service(
        session=db,
        motoboy_id=motoboy_id,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )
