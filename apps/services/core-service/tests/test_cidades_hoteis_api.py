import uuid

import pytest

from app.core.security import create_access_token, get_password_hash
from app.models.usuario import Usuario


@pytest.fixture
def admin_headers(db_session):
    admin = Usuario(
        nome="Admin Integracao",
        email="admin.integracao@teste.local",
        senha_hash=get_password_hash("senha-teste-integracao"),
        is_admin=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    token = create_access_token(admin.id)
    return {"Authorization": f"Bearer {token}"}


def test_criar_cidade_valida_retorna_201(client, admin_headers):
    payload = {"nome": "Cidade Teste"}

    response = client.post(
        "/api/v1/cidades",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 201

    dados = response.json()

    assert dados["nome"] == "Cidade Teste"
    assert uuid.UUID(dados["id"])
    assert dados["limite_territorial"] is None
    assert set(dados) == {"id", "nome", "limite_territorial"}


def test_criar_cidade_duplicada_retorna_409(client, admin_headers):
    payload = {"nome": "Cidade Duplicada"}

    primeira_resposta = client.post(
        "/api/v1/cidades",
        json=payload,
        headers=admin_headers,
    )
    assert primeira_resposta.status_code == 201

    segunda_resposta = client.post(
        "/api/v1/cidades",
        json=payload,
        headers=admin_headers,
    )

    assert segunda_resposta.status_code == 409
    assert "detail" in segunda_resposta.json()


@pytest.mark.parametrize("nome", ["", "   "])
def test_criar_cidade_nome_invalido_retorna_422(client, admin_headers, nome):
    response = client.post(
        "/api/v1/cidades",
        json={"nome": nome},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert "detail" in response.json()


def test_listar_hoteis_retorna_200(client):
    response = client.get("/api/v1/hoteis")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_criar_hotel_valido_retorna_201(client, admin_headers):
    resposta_cidade = client.post(
        "/api/v1/cidades",
        json={"nome": "Cidade do Hotel Teste"},
        headers=admin_headers,
    )

    assert resposta_cidade.status_code == 201
    cidade_id = resposta_cidade.json()["id"]

    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Integração",
            "cidade_id": cidade_id,
            "categoria_estrelas": 4,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201

    dados = response.json()

    assert uuid.UUID(dados["id"])
    assert dados["nome"] == "Hotel Integração"
    assert dados["categoria_estrelas"] == 4
    assert dados["cidade"]["id"] == cidade_id
    assert dados["cidade"]["nome"] == "Cidade do Hotel Teste"


def test_criar_hotel_cidade_inexistente_retorna_404(client, admin_headers):
    cidade_id_inexistente = str(uuid.uuid4())

    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Sem Cidade",
            "cidade_id": cidade_id_inexistente,
            "categoria_estrelas": 3,
        },
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert "detail" in response.json()


@pytest.mark.parametrize("nome", ["", "   "])
def test_criar_hotel_nome_invalido_retorna_422(client, admin_headers, nome):
    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": nome,
            "cidade_id": str(uuid.uuid4()),
            "categoria_estrelas": 3,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert "detail" in response.json()


@pytest.mark.parametrize("estrelas", [0, 6])
def test_criar_hotel_categoria_estrelas_invalida_retorna_422(
    client, admin_headers, estrelas
):
    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Categoria Inválida",
            "cidade_id": str(uuid.uuid4()),
            "categoria_estrelas": estrelas,
        },
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert "detail" in response.json()


def test_listar_cidades_retorna_cidade_criada(client, admin_headers):
    resposta_criacao = client.post(
        "/api/v1/cidades",
        json={"nome": "Cidade Listagem Teste"},
        headers=admin_headers,
    )

    assert resposta_criacao.status_code == 201
    cidade_id = resposta_criacao.json()["id"]

    response = client.get("/api/v1/cidades")

    assert response.status_code == 200

    cidades = response.json()

    assert isinstance(cidades, list)
    assert any(
        cidade["id"] == cidade_id
        and cidade["nome"] == "Cidade Listagem Teste"
        for cidade in cidades
    )


def test_listar_hoteis_filtra_por_cidade(client, admin_headers):
    cidade_a = client.post(
        "/api/v1/cidades",
        json={"nome": "Cidade A"},
        headers=admin_headers,
    )
    cidade_b = client.post(
        "/api/v1/cidades",
        json={"nome": "Cidade B"},
        headers=admin_headers,
    )

    assert cidade_a.status_code == 201
    assert cidade_b.status_code == 201

    cidade_a_id = cidade_a.json()["id"]
    cidade_b_id = cidade_b.json()["id"]

    for nome, cidade_id in [
        ("Hotel A", cidade_a_id),
        ("Hotel B", cidade_b_id),
    ]:
        response = client.post(
            "/api/v1/hoteis",
            json={"nome": nome, "cidade_id": cidade_id},
            headers=admin_headers,
        )
        assert response.status_code == 201

    response = client.get(
        "/api/v1/hoteis",
        params={"cidade_id": cidade_a_id},
    )

    assert response.status_code == 200

    hoteis = response.json()

    assert len(hoteis) == 1
    assert hoteis[0]["nome"] == "Hotel A"
    assert hoteis[0]["cidade"]["id"] == cidade_a_id


def test_listar_hoteis_cidade_inexistente_retorna_404(client):
    response = client.get(
        "/api/v1/hoteis",
        params={"cidade_id": str(uuid.uuid4())},
    )

    assert response.status_code == 404
    assert "detail" in response.json()
