"""Schemas Pydantic de entrada e saída para `Manutencao`."""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ManutencaoBase(BaseModel):
    """Campos básicos compartilhados pelos schemas de manutenção."""

    data_manutencao: date
    tipo: NonEmptyStr
    descricao: str | None = None


class ManutencaoResponse(ManutencaoBase):
    """Representação serializada de uma manutenção."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    moto_id: int
    valor: float
    quilometragem_manutencao: int


class ManutencaoCreate(ManutencaoBase):
    """Payload de criação de manutenção."""

    valor: float = Field(..., gt=0)
    quilometragem_manutencao: int = Field(..., ge=0)


class ManutencaoUpdate(BaseModel):
    """Payload de atualização de manutenção."""

    valor: float = Field(..., gt=0)
    tipo: NonEmptyStr
    descricao: str | None = None
