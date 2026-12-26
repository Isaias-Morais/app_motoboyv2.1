from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from datetime import date

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ManutencaoBase(BaseModel):
    data_manutencao: date
    tipo: NonEmptyStr
    descricao: str | None = None

class ManutencaoResponse(ManutencaoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    moto_id: int
    valor: float
    quilometragem_manutencao: int

class ManutencaoCreate(ManutencaoBase):
    valor: float = Field(..., gt=0)
    quilometragem_manutencao: int = Field(..., ge=0)


class ManutencaoUpdate(BaseModel):
    valor: float = Field(..., gt=0)
    tipo: NonEmptyStr
    descricao: str | None = None


class ManutencaoDelete(BaseModel):
    id: int

