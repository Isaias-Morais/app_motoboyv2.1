from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class MotoBase(BaseModel):
    marca: NonEmptyStr
    modelo: NonEmptyStr
    ano: int = Field(..., ge=1900, le=2100)


class MotoCreate(MotoBase):
    quilometragem: int = Field(..., ge=0)
    consumo: float = Field(default=0, ge=0)


class MotoResponse(MotoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quilometragem: int
    consumo: float = 0


class MotoUpdate(BaseModel):
    marca: NonEmptyStr
    modelo: NonEmptyStr
    ano: int = Field(..., ge=1900, le=2100)


class MotoKmUpdate(BaseModel):
    quilometragem: int = Field(..., ge=0)
