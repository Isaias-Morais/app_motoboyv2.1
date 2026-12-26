"""Schemas Pydantic de entrada e saída para `Dia_de_trabalho`."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DiaDeTrabalhoBase(BaseModel):
    """Campos básicos de quilometragem e ganhos de um dia trabalhado."""

    quilometragem_inicial: int = Field(..., ge=0)
    quilometragem_final: int = Field(..., ge=0)
    ganho_bruto: float = Field(..., ge=0)


class DiaDeTrabalhoCreate(DiaDeTrabalhoBase):
    """Payload de criação de dia de trabalho."""

    data_trabalhada: date


class DiaDeTrabalhoResponse(DiaDeTrabalhoBase):
    """Representação serializada de um dia de trabalho."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    data_trabalhada: date
    moto_id: int


class DiaDeTrabalhoUpdate(BaseModel):
    """Payload de atualização parcial de dia de trabalho."""

    quilometragem_inicial: int | None = Field(default=None, ge=0)
    quilometragem_final: int | None = Field(default=None, ge=0)
    ganho_bruto: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def rejeitar_campos_nulos_explicitos(self):
        """Rejeita campos enviados explicitamente com valor `null`."""
        for campo in self.model_fields_set:
            if getattr(self, campo) is None:
                raise ValueError(f"O campo '{campo}' não pode ser nulo.")
        return self
