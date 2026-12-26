from pydantic import BaseModel, ConfigDict, Field, model_validator
from datetime import date

class DiaDeTrabalhoBase(BaseModel):
    quilometragem_inicial: int = Field(..., ge=0)
    quilometragem_final: int = Field(..., ge=0)
    ganho_bruto: float = Field(..., ge=0)

class DiaDeTrabalhoCreate(DiaDeTrabalhoBase):
    data_trabalhada:date


class DiaDeTrabalhoResponse(DiaDeTrabalhoBase):
    model_config = ConfigDict(from_attributes=True)

    id:int
    data_trabalhada: date
    moto_id: int

class DiaDeTrabalhoUpdate(BaseModel):
    quilometragem_inicial: int | None = Field(default=None, ge=0)
    quilometragem_final: int | None = Field(default=None, ge=0)
    ganho_bruto: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def rejeitar_campos_nulos_explicitos(self):
        for campo in self.model_fields_set:
            if getattr(self, campo) is None:
                raise ValueError(f"O campo '{campo}' não pode ser nulo.")
        return self

class DiaDeTrabalhoDelete(BaseModel):
    data_dia:date

