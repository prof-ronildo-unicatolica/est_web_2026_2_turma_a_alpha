import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ComodidadeCreateSchema(BaseModel):
    nome: str = Field(min_length=1, max_length=100)

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, valor: str) -> str:
        nome = valor.strip()

        if not nome:
            raise ValueError("O nome da comodidade nao pode ser vazio.")

        return nome


class ComodidadeResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str


class HotelComodidadeCreateSchema(BaseModel):
    comodidade_id: uuid.UUID
