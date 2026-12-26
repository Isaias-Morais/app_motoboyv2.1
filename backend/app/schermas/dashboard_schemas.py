from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class DashboardBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lucro_bruto: Decimal
    gasto_combustivel_km: Decimal
    gasto_manutencao_km: Decimal
    km_rodados: int
    lucro_liquido: Decimal


class DashboardGastoMedio(DashboardBase):
    gasto_medio_manutencao: Decimal
    gasto_media_abastecimento: Decimal


class DashboardPeriodoResponse(BaseModel):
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
