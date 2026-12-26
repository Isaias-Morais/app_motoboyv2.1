from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def _normalizar_email(value):
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _validar_senha_max_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("A senha deve ter no máximo 72 bytes.")
    return value


class MotoboyBase(BaseModel):
    id:int
    nome:str
    email:str


class MotoboyCreate(BaseModel):
    nome: NonEmptyStr
    email: EmailStr
    senha: str = Field(..., min_length=8)
    idade: int = Field(..., ge=18)

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, value):
        return _normalizar_email(value)

    @field_validator("senha")
    @classmethod
    def validar_senha_bytes(cls, value: str) -> str:
        return _validar_senha_max_bytes(value)


class MotoboyResponse(MotoboyBase):
    model_config = ConfigDict(from_attributes=True)

    idade: int
    moto_ativa: int | None = None


class MotoboyMoto(BaseModel):
    motos:list


class MotoboyUpdate(BaseModel):
    nome: NonEmptyStr
    email: EmailStr
    idade: int = Field(..., ge=18)

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, value):
        return _normalizar_email(value)


class MotoboyPassUpdate(BaseModel):
    senha_atual: str = Field(..., min_length=1)
    senha_nova: str = Field(..., min_length=8)

    @field_validator("senha_nova")
    @classmethod
    def validar_senha_nova_bytes(cls, value: str) -> str:
        return _validar_senha_max_bytes(value)


class MotoboyMotoUpdate(BaseModel):
    moto_ativa:int
