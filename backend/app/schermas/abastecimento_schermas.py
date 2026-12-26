"""Schemas Pydantic de entrada e saída para `Abastecimento`."""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class AbatecimentoBase(BaseModel):
    """Campos obrigatórios para registro de abastecimento."""

    data: date
    posto: NonEmptyStr
    litros: float = Field(..., gt=0)
    valor: float = Field(..., gt=0)
    tanque_completo: bool = False
    quilometragem_abastecimento: int = Field(..., ge=0)


class AbastecimentoResponse(BaseModel):
    """Representação serializada de um abastecimento."""

    model_config = ConfigDict(from_attributes=True)

    data_abastecimento: date | None = None
    posto: str
    litros: float
    valor: float
    tanque_completo: bool = False
    quilometragem_abastecimento: int
    id: int


class AbastecimentoCreate(AbatecimentoBase):
    """Payload de criação de abastecimento."""


class AbastecimentoUpdate(BaseModel):
    """Payload de atualização de abastecimento."""

    posto: NonEmptyStr
    litros: float = Field(..., gt=0)
    valor: float = Field(..., gt=0)
    tanque_completo: bool = False
