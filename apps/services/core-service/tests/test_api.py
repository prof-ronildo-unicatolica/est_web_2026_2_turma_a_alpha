import uuid
from unittest.mock import patch

import pytest

from app.core.security import create_access_token, get_password_hash
from app.models.usuario import Usuario
from app.repositories.tutorial_repository import TutorialRepository


# 1. Teste de 200 OK
def test_get_sobre_returns_200(client, db_session):
    repo = TutorialRepository(db_session)
    repo.create_professor(
        nome="Ronildo Silva",
        email="ronildo@ufc.br",
        sala="Sala 07",
        biografia="Professor",
    )

    response = client.get("/api/v1/sobre")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["equipe"] == "Alpha"
    assert json_data["professor"]["nome"] == "Ronildo Silva"


# 2. Teste de 404 Not Found
def test_get_professor_inexistente_returns_404(client):
    id_fake = uuid.uuid4()
    response = client.get(f"/api/v1/sobre/professores/{id_fake}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Professor nao encontrado"


# 3. Teste de 201 Created para Disciplina
@patch("app.services.tutorial_service.publish_event")
def test_criar_disciplina_returns_201(mock_publish, client, db_session):
    repo = TutorialRepository(db_session)
    prof = repo.create_professor(
        nome="Ronildo Silva",
        email="ronildo@ufc.br",
        sala="Sala 07",
        biografia="Professor",
    )
    payload = {
        "nome": "Inteligencia Artificial",
        "ano": 2026,
        "semestre": 2,
        "professor_id": str(prof.id),
    }
    response = client.post("/api/v1/sobre/disciplinas", json=payload)
    assert response.status_code == 201
    assert response.json()["nome"] == "Inteligencia Artificial"
    mock_publish.assert_called_once()


# 4. Teste de 422 Unprocessable Entity para Disciplina
def test_criar_disciplina_com_dados_invalidos_returns_422(client):
    payload = {
        "nome": "Disciplina Sem Ano",
        "semestre": 2,
    }
    response = client.post("/api/v1/sobre/disciplinas", json=payload)
    assert response.status_code == 422


# 5. Teste de 500 Internal Server Error
def test_trigger_server_error_returns_500(client):
    response = client.get("/api/v1/debug/error")
    assert response.status_code == 500
    assert response.text == "Internal Server Error"


@pytest.fixture
def admin_headers(db_session):
    admin = Usuario(
        nome="Admin API",
        email="admin.api@teste.local",
        senha_hash=get_password_hash("senha-teste-api"),
        is_admin=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    token = create_access_token(admin.id)
    return {"Authorization": f"Bearer {token}"}


def test_criar_cidade_com_geojson_returns_201(client, admin_headers):
    geojson = {
        "type": "Polygon",
        "coordinates": [
            [[0, 0], [1, 0], [1, 1], [0, 0]],
        ],
    }

    payload = {
        "nome": "Quixadá",
        "limite_territorial": geojson,
    }

    response = client.post(
        "/api/v1/cidades",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["nome"] == "Quixadá"
    assert response.json()["limite_territorial"] == geojson
    assert response.json()["id"] is not None


def test_criar_cidade_com_geojson_invalido_returns_422(client, admin_headers):
    payload = {
        "nome": "Cidade Invalida",
        "limite_territorial": {
            "type": "Polygon",
            "coordinates": [
                [[0, 0], [1, 0], [1, 1], [0, 1]]
            ],
        },
    }

    response = client.post(
        "/api/v1/cidades",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422

    cidades = client.get("/api/v1/cidades")

    assert cidades.status_code == 200
    assert all(
        cidade["nome"] != "Cidade Invalida"
        for cidade in cidades.json()
    )


def test_criar_hotel_com_categoria_estrelas_returns_201(client, admin_headers):
    response_cidade = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza"},
        headers=admin_headers,
    )

    assert response_cidade.status_code == 201

    cidade_id = response_cidade.json()["id"]

    payload = {
        "nome": "Hotel Cinco Estrelas",
        "cidade_id": cidade_id,
        "categoria_estrelas": 5,
    }

    response = client.post(
        "/api/v1/hoteis",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["nome"] == "Hotel Cinco Estrelas"
    assert response.json()["categoria_estrelas"] == 5
    assert response.json()["cidade"]["id"] == cidade_id


@pytest.mark.parametrize("categoria_estrelas", [0, 6, -1])
def test_criar_hotel_com_categoria_estrelas_invalida_returns_422(
    client, admin_headers, categoria_estrelas
):
    response_cidade = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza"},
        headers=admin_headers,
    )

    assert response_cidade.status_code == 201

    payload = {
        "nome": "Hotel Categoria Invalida",
        "cidade_id": response_cidade.json()["id"],
        "categoria_estrelas": categoria_estrelas,
    }

    response = client.post(
        "/api/v1/hoteis",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422


@pytest.mark.parametrize("categoria_estrelas", [1, 5])
def test_criar_hotel_com_categoria_estrelas_valida_returns_201(
    client, admin_headers, categoria_estrelas
):
    response_cidade = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza"},
        headers=admin_headers,
    )

    assert response_cidade.status_code == 201

    payload = {
        "nome": "Hotel Categoria Valida",
        "cidade_id": response_cidade.json()["id"],
        "categoria_estrelas": categoria_estrelas,
    }

    response = client.post(
        "/api/v1/hoteis",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["categoria_estrelas"] == categoria_estrelas


def test_listar_hoteis_retorna_categoria_estrelas(client, admin_headers):
    response_cidade = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza"},
        headers=admin_headers,
    )

    assert response_cidade.status_code == 201

    cidade_id = response_cidade.json()["id"]

    response_hotel = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Central",
            "cidade_id": cidade_id,
            "categoria_estrelas": 4,
        },
        headers=admin_headers,
    )

    assert response_hotel.status_code == 201

    response = client.get("/api/v1/hoteis")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["nome"] == "Hotel Central"
    assert response.json()[0]["categoria_estrelas"] == 4
    assert response.json()[0]["cidade"]["id"] == cidade_id


def test_listar_cidades_retorna_limite_territorial(client, admin_headers):
    geojson = {
        "type": "Polygon",
        "coordinates": [
            [[0, 0], [1, 0], [1, 1], [0, 0]],
        ],
    }

    response_cidade = client.post(
        "/api/v1/cidades",
        json={
            "nome": "Quixadá",
            "limite_territorial": geojson,
        },
        headers=admin_headers,
    )

    assert response_cidade.status_code == 201

    response = client.get("/api/v1/cidades")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["nome"] == "Quixadá"
    assert response.json()[0]["limite_territorial"] == geojson
    assert response.json()[0]["id"] == response_cidade.json()["id"]
