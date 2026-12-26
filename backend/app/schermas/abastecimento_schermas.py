from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from datetime import date
from decimal import Decimal
from sqlalchemy import false

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class AbatecimentoBase(BaseModel):
    data:date
    posto: NonEmptyStr
    litros: float = Field(..., gt=0)
    valor: float = Field(..., gt=0)
    tanque_completo:bool = False
    quilometragem_abastecimento: int = Field(..., ge=0)


class AbastecimentoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    data_abastecimento: date | None = None
    posto: str
    litros: float
    valor: float
    tanque_completo: bool = False
    quilometragem_abastecimento: int
    id:int


class AbastecimentoCreate(AbatecimentoBase):
    pass

class AbastecimentoUpdate(BaseModel):
    posto: NonEmptyStr
    litros: float = Field(..., gt=0)
    valor: float = Field(..., gt=0)
    tanque_completo: bool = False


class AbastecimentoDelete(BaseModel):
    id: int