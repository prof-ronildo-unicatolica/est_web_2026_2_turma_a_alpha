import uuid
from typing import List

from pydantic import BaseModel, ConfigDict, Field, field_validator


def validar_anel_geojson(anel: list) -> bool:
    if not isinstance(anel, list) or len(anel) < 4:
        return False

    for ponto in anel:
        if not isinstance(ponto, list) or len(ponto) != 2:
            return False

        longitude, latitude = ponto

        if (
            isinstance(longitude, bool)
            or isinstance(latitude, bool)
            or not isinstance(longitude, (int, float))
            or not isinstance(latitude, (int, float))
        ):
            return False

        if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
            return False

    if anel[0] != anel[-1]:
        return False

    return len({tuple(ponto) for ponto in anel[:-1]}) >= 3

class CidadeCreateSchema(BaseModel):
    """O que o cliente envia em POST /cidades.

    Nao tem 'id': quem gera o identificador e o servidor.
    """

    nome: str = Field(min_length=1, max_length=100)

    limite_territorial: dict | None = None

    @field_validator("limite_territorial")
    @classmethod
    def validar_limite_territorial(cls, valor: dict | None) -> dict | None:
        if valor is None:
            return None

        if valor.get("type") not in ("Polygon", "MultiPolygon"):
            raise ValueError(
                "O limite territorial deve ser um GeoJSON do tipo Polygon ou MultiPolygon."
            )

        coordenadas = valor.get("coordinates")

        if not isinstance(coordenadas, list) or not coordenadas:
            raise ValueError(
                "O GeoJSON deve possuir uma lista de coordenadas não vazia."
            )

        if valor["type"] == "Polygon":
            poligonos = [coordenadas]
        else:
            poligonos = coordenadas

        for poligono in poligonos:
            if not isinstance(poligono, list) or not poligono:
                raise ValueError(
                    "Cada polígono deve possuir pelo menos um anel."
                )

            for anel in poligono:
                if not validar_anel_geojson(anel):
                    raise ValueError(
                        "O GeoJSON possui um anel com coordenadas inválidas ou não fechado."
                    )

        return valor


class CidadeResponseSchema(BaseModel):
    """O que a API devolve.

    O 'id' e obrigatorio para permitir que outros recursos,
    como Hotel, referenciem esta cidade.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str

    limite_territorial: dict | None = None


class HotelCreateSchema(BaseModel):
    """O que o cliente envia em POST /hoteis.

    A cidade entra como ID, nao como objeto: assim nao ha duvida se e para
    reaproveitar uma cidade existente ou criar uma nova (e sempre reaproveitar).
    """

    nome: str = Field(min_length=1, max_length=100)
    cidade_id: uuid.UUID

    categoria_estrelas: int | None = Field(default=None, ge=1, le=5)


class HotelResponseSchema(BaseModel):
    """O que a API devolve.

    A cidade vem ANINHADA e completa: sem isso o frontend precisaria de uma
    requisicao extra por hotel so para descobrir o nome da cidade.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nome: str
    categoria_estrelas: int | None = Field(default=None, ge=1, le=5)
    cidade: CidadeResponseSchema


class CidadeComHoteisSchema(CidadeResponseSchema):
    """Cidade com a lista de hoteis dentro. Usada so onde ela for pedida
    explicitamente -- ver a nota sobre recursao infinita no item 4."""

    hoteis: List[HotelResponseSchema] = []
