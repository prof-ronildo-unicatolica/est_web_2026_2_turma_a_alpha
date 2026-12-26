import uuid

from pydantic import BaseModel, Field


class CidadeCatalogoSchema(BaseModel):
    cidade_id: uuid.UUID
    nome: str


class QuartoCatalogoSchema(BaseModel):
    quarto_id: uuid.UUID
    numero: str
    tipo: str
    preco_diaria: float = Field(ge=0)
    max_adultos: int = Field(ge=1)
    max_criancas: int = Field(ge=0)


class HotelCatalogoSchema(BaseModel):
    hotel_id: uuid.UUID
    nome: str
    categoria_estrelas: int | None = Field(
        default=None,
        ge=1,
        le=5,
    )
    cidade: CidadeCatalogoSchema
    quartos: list[QuartoCatalogoSchema]
    comodidades: list[str]