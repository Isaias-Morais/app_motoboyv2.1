from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException
from sqlalchemy.orm import Session
from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
from backend.app.models.moto_model import Moto
from backend.app.schermas.dashboard_schemas import DashboardGastoMedio
from backend.app.repository.abastecimento_repository import listar_abastecimentos_periodo
from backend.app.repository.dia_de_trabalho_repositorio import (
    buscar_dia_de_trabalho_data,
    listar_dias_de_trabalho_periodo,
)
from backend.app.repository.manutencao_repository import listar_manutencoes_periodo
from backend.app.service.motoboy_service import busca_moto_ativa_service


def _arredondar(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _para_decimal(valor) -> Decimal:
    return valor if isinstance(valor, Decimal) else Decimal(str(valor))


def dashboard_dia_service(session:Session,motoboy_id:int,data:date):
    """Calcula o resumo diário (`/dashboard/resumo`) com lucro líquido estimado.

    Utiliza rateio por média móvel dos últimos 30 dias (custo por km do período
    multiplicado pela quilometragem rodada no dia), diferente de
    `/dashboard/relatorio`, que calcula o caixa realizado no intervalo.
    """

    moto:Moto = busca_moto_ativa_service(session=session,motoboy_id=motoboy_id)

    dia:Dia_de_trabalho = buscar_dia_de_trabalho_data(session=session, moto_id=moto.id, data=data)

    if not dia:
        raise HTTPException(status_code=(404),detail='dia de trabalho não registrado')

    km_pecorrido = (dia.quilometragem_final - dia.quilometragem_inicial)
    data_inicio_periodo = data - timedelta(days=29)

    dias_registrados = listar_dias_de_trabalho_periodo(
        session, moto.id, data_inicio_periodo, data
    )
    abastecimentos = listar_abastecimentos_periodo(
        session, moto.id, data_inicio_periodo, data
    )
    manutencoes = listar_manutencoes_periodo(
        session, moto.id, data_inicio_periodo, data
    )

    ganho_bruto = _para_decimal(dia.ganho_bruto)
    km_periodo = sum(
        max(0, item.quilometragem_final - item.quilometragem_inicial)
        for item in dias_registrados
    )
    valor_abastecimento_periodo = sum(
        (_para_decimal(item.valor) for item in abastecimentos),
        Decimal("0"),
    )
    valor_manutencao_periodo = sum(
        (_para_decimal(item.valor) for item in manutencoes),
        Decimal("0"),
    )
    valor_abastecimento_km = (
        valor_abastecimento_periodo / km_periodo if km_periodo else Decimal("0")
    )
    valor_manutencao_km = (
        valor_manutencao_periodo / km_periodo if km_periodo else Decimal("0")
    )
    valor_abastecimento_dia = km_pecorrido * valor_abastecimento_km
    valor_manutencao_dia = km_pecorrido * valor_manutencao_km
    lucro_liquido = ganho_bruto - (
        valor_manutencao_dia + valor_abastecimento_dia
    )

    dashboard = DashboardGastoMedio(
        lucro_bruto=_arredondar(ganho_bruto),
        gasto_manutencao_km=_arredondar(valor_manutencao_km),
        gasto_combustivel_km=_arredondar(valor_abastecimento_km),
        km_rodados=km_pecorrido,
        gasto_media_abastecimento=_arredondar(valor_abastecimento_dia),
        gasto_medio_manutencao=_arredondar(valor_manutencao_dia),
        lucro_liquido=_arredondar(lucro_liquido),
    )
    return dashboard






