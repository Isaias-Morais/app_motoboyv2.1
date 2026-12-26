"""Cálculo do relatório consolidado por período em regime de caixa realizado."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.repository.abastecimento_repository import somar_abastecimentos_periodo
from backend.app.repository.dia_de_trabalho_repositorio import (
    resumir_dias_de_trabalho_periodo,
)
from backend.app.repository.manutencao_repository import somar_manutencoes_periodo
from backend.app.schermas.dashboard_schemas import DashboardPeriodoResponse
from backend.app.service.motoboy_service import busca_moto_ativa_service

MAX_DIAS_PERIODO = 366


def _arredondar(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _para_decimal(valor) -> Decimal:
    return valor if isinstance(valor, Decimal) else Decimal(str(valor))


def dashboard_periodo_service(
    session: Session,
    motoboy_id: int,
    data_inicio: date,
    data_fim: date,
) -> DashboardPeriodoResponse:
    """Calcula o relatório por período (`/dashboard/relatorio`) via agregações SQL.

    Limita a janela máxima a `MAX_DIAS_PERIODO` dias para evitar varreduras
    excessivas e preserva precisão `Decimal` com arredondamento `ROUND_HALF_UP`.
    """
    if data_inicio > data_fim:
        raise HTTPException(
            status_code=400,
            detail="A data inicial não pode ser posterior à data final.",
        )

    if (data_fim - data_inicio).days + 1 > MAX_DIAS_PERIODO:
        raise HTTPException(
            status_code=400,
            detail="O período máximo permitido para o relatório é de 366 dias.",
        )

    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)

    total_dias, ganhos_raw, km_rodados = resumir_dias_de_trabalho_periodo(
        session, moto.id, data_inicio, data_fim
    )
    ganhos = _para_decimal(ganhos_raw)
    gasto_combustivel = _para_decimal(
        somar_abastecimentos_periodo(session, moto.id, data_inicio, data_fim)
    )
    gasto_manutencao = _para_decimal(
        somar_manutencoes_periodo(session, moto.id, data_inicio, data_fim)
    )
    gastos = gasto_combustivel + gasto_manutencao
    lucro_liquido = ganhos - gastos

    return DashboardPeriodoResponse(
        data_inicio=data_inicio,
        data_fim=data_fim,
        total_dias_trabalhados=total_dias,
        ganhos=_arredondar(ganhos),
        gasto_combustivel=_arredondar(gasto_combustivel),
        gasto_manutencao=_arredondar(gasto_manutencao),
        gastos=_arredondar(gastos),
        lucro_liquido=_arredondar(lucro_liquido),
        km_rodados=km_rodados,
        media_ganhos_por_dia=(
            _arredondar(ganhos / total_dias) if total_dias else Decimal("0.00")
        ),
        media_gastos_por_dia=(
            _arredondar(gastos / total_dias) if total_dias else Decimal("0.00")
        ),
        lucro_medio_por_dia=(
            _arredondar(lucro_liquido / total_dias) if total_dias else Decimal("0.00")
        ),
        custo_por_km=(
            _arredondar(gastos / km_rodados) if km_rodados else Decimal("0.00")
        ),
    )
