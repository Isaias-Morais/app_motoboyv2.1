from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.repository.abastecimento_repository import listar_abastecimentos_periodo
from backend.app.repository.dia_de_trabalho_repositorio import listar_dias_de_trabalho_periodo
from backend.app.repository.manutencao_repository import listar_manutencoes_periodo
from backend.app.schermas.dashboard_schemas import DashboardPeriodoResponse
from backend.app.service.motoboy_service import busca_moto_ativa_service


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
    """Calcula o relatório por período (`/dashboard/relatorio`) em regime de caixa realizado.

    Soma os ganhos, abastecimentos e manutenções efetivamente registrados no
    intervalo selecionado, distinto do rateio estimado por média móvel de
    30 dias utilizado por `/dashboard/resumo`.
    """
    if data_inicio > data_fim:
        raise HTTPException(
            status_code=400,
            detail="A data inicial não pode ser posterior à data final.",
        )

    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)

    dias = listar_dias_de_trabalho_periodo(session, moto.id, data_inicio, data_fim)
    abastecimentos = listar_abastecimentos_periodo(session, moto.id, data_inicio, data_fim)
    manutencoes = listar_manutencoes_periodo(session, moto.id, data_inicio, data_fim)

    total_dias = len(dias)
    ganhos = sum((_para_decimal(dia.ganho_bruto) for dia in dias), Decimal("0"))
    km_rodados = sum(
        max(0, dia.quilometragem_final - dia.quilometragem_inicial)
        for dia in dias
    )
    gasto_combustivel = sum(
        (_para_decimal(item.valor) for item in abastecimentos),
        Decimal("0"),
    )
    gasto_manutencao = sum(
        (_para_decimal(item.valor) for item in manutencoes),
        Decimal("0"),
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
        media_ganhos_por_dia=_arredondar(ganhos / total_dias) if total_dias else Decimal("0.00"),
        media_gastos_por_dia=_arredondar(gastos / total_dias) if total_dias else Decimal("0.00"),
        lucro_medio_por_dia=_arredondar(lucro_liquido / total_dias) if total_dias else Decimal("0.00"),
        custo_por_km=_arredondar(gastos / km_rodados) if km_rodados else Decimal("0.00"),
    )
