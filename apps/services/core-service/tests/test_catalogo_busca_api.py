import pytest


def test_catalogo_publico_sem_token_retorna_lista_vazia(client):
    response = client.get("/api/v1/catalogo/hoteis")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "parametros",
    [
        {"cidade_id": "invalido"},
        {"estrelas": 0},
        {"estrelas": 6},
        {"adultos": 0},
        {"criancas": -1},
    ],
)
def test_catalogo_rejeita_parametros_invalidos(client, parametros):
    response = client.get(
        "/api/v1/catalogo/hoteis",
        params=parametros,
    )

    assert response.status_code == 422

def test_catalogo_retorna_503_quando_mongodb_indisponivel(
    client, monkeypatch
):
    from unittest.mock import AsyncMock

    from pymongo.errors import ServerSelectionTimeoutError

    from app.services.catalogo_busca_service import CatalogoBuscaService

    monkeypatch.setattr(
        CatalogoBuscaService,
        "buscar_hoteis",
        AsyncMock(
            side_effect=ServerSelectionTimeoutError(
                "MongoDB indisponivel"
            )
        ),
    )

    response = client.get("/api/v1/catalogo/hoteis")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Catalogo de hoteis temporariamente indisponivel."
    }

def test_catalogo_retorna_hotel_com_quartos(client, monkeypatch):
    from unittest.mock import AsyncMock

    from app.services.catalogo_busca_service import CatalogoBuscaService

    hotel_id = "550e8400-e29b-41d4-a716-446655440001"
    cidade_id = "550e8400-e29b-41d4-a716-446655440002"
    quarto_id = "550e8400-e29b-41d4-a716-446655440003"

    documentos = [
        {
            "_id": hotel_id,
            "hotel_id": hotel_id,
            "nome": "Hotel Central",
            "categoria_estrelas": 4,
            "cidade": {
                "cidade_id": cidade_id,
                "nome": "Quixada",
            },
            "quartos": [
                {
                    "quarto_id": quarto_id,
                    "numero": "101",
                    "tipo": "Casal",
                    "preco_diaria": 250.00,
                    "max_adultos": 2,
                    "max_criancas": 1,
                }
            ],
            "comodidades": ["Wi-Fi"],
        }
    ]

    busca_mock = AsyncMock(return_value=documentos)

    monkeypatch.setattr(
        CatalogoBuscaService,
        "buscar_hoteis",
        busca_mock,
    )

    response = client.get(
        "/api/v1/catalogo/hoteis",
        params={
            "cidade_id": cidade_id,
            "estrelas": 4,
            "adultos": 2,
            "criancas": 1,
        },
    )

    assert response.status_code == 200

    resultado = response.json()

    assert len(resultado) == 1
    assert resultado[0]["hotel_id"] == hotel_id
    assert resultado[0]["nome"] == "Hotel Central"
    assert resultado[0]["categoria_estrelas"] == 4
    assert resultado[0]["cidade"]["nome"] == "Quixada"
    assert resultado[0]["quartos"][0]["numero"] == "101"
    assert resultado[0]["comodidades"] == ["Wi-Fi"]

    busca_mock.assert_awaited_once_with(
        cidade_id=cidade_id,
        estrelas=4,
        adultos=2,
        criancas=1,
    )