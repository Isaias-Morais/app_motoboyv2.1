"""Schemas Pydantic de entrada e saída para `Moto`."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class MotoBase(BaseModel):
    """Campos básicos compartilhados pelos schemas de moto."""

    marca: NonEmptyStr
    modelo: NonEmptyStr
    ano: int = Field(..., ge=1900, le=2100)


class MotoCreate(MotoBase):
    """Payload de cadastro de uma nova moto."""

    quilometragem: int = Field(..., ge=0)
    consumo: float = Field(default=0, ge=0)


class MotoResponse(MotoBase):
    """Representação serializada de uma moto."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    quilometragem: int
    consumo: float = 0


class MotoUpdate(BaseModel):
    """Payload de atualização cadastral de moto."""

    marca: NonEmptyStr
    modelo: NonEmptyStr
    ano: int = Field(..., ge=1900, le=2100)


class MotoKmUpdate(BaseModel):
    """Schema interno para atualização controlada de hodômetro."""

    quilometragem: int = Field(..., ge=0)
