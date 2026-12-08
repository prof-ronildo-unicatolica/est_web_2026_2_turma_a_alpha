import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class QuartoBaseSchema(BaseModel):
    numero: str = Field(min_length=1, max_length=10)
    tipo: str = Field(min_length=1, max_length=50)
    preco_diaria: Decimal = Field(
        ge=Decimal("0"),
        max_digits=10,
        decimal_places=2,
    )
    max_adultos: int = Field(ge=1)
    max_criancas: int = Field(default=0, ge=0)


class QuartoCreateSchema(QuartoBaseSchema):
    hotel_id: uuid.UUID


class QuartoUpdateSchema(BaseModel):
    numero: str | None = Field(
        default=None,
        min_length=1,
        max_length=10,
    )
    tipo: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
    )
    preco_diaria: Decimal | None = Field(
        default=None,
        ge=Decimal("0"),
        max_digits=10,
        decimal_places=2,
    )
    max_adultos: int | None = Field(
        default=None,
        ge=1,
    )
    max_criancas: int | None = Field(
        default=None,
        ge=0,
    )


class QuartoResponseSchema(QuartoBaseSchema):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hotel_id: uuid.UUID
