"""Schemas Pydantic de saída para resumo diário e relatório por período."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class DashboardBase(BaseModel):
    """Indicadores básicos de ganhos, custos por km e lucro líquido."""

    model_config = ConfigDict(from_attributes=True)

    lucro_bruto: Decimal
    gasto_combustivel_km: Decimal
    gasto_manutencao_km: Decimal
    km_rodados: int
    lucro_liquido: Decimal


class DashboardGastoMedio(DashboardBase):
    """Resposta do resumo diário estimado por média móvel de 30 dias."""

    gasto_medio_manutencao: Decimal
    gasto_media_abastecimento: Decimal


class DashboardPeriodoResponse(BaseModel):
    """Resposta do relatório consolidado por período em caixa realizado."""

    model_config = ConfigDict(from_attributes=True)

    data_inicio: date
    data_fim: date
    total_dias_trabalhados: int
    ganhos: Decimal
    gasto_combustivel: Decimal
    gasto_manutencao: Decimal
    gastos: Decimal
    lucro_liquido: Decimal
    km_rodados: int
    media_ganhos_por_dia: Decimal
    media_gastos_por_dia: Decimal
    lucro_medio_por_dia: Decimal
    custo_por_km: Decimal
