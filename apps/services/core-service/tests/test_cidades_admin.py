import uuid
from datetime import timedelta

import pytest

from app.core.security import create_access_token, get_password_hash
from app.models.usuario import Usuario


@pytest.fixture
def usuarios_cidades_admin(db_session):
    """Cria usuarios admin e cliente isolados para os testes de cidades."""
    admin = Usuario(
        nome="Admin Cidades",
        email="admin.cidades@teste.local",
        senha_hash=get_password_hash("senha-teste-admin"),
        is_admin=True,
    )
    cliente = Usuario(
        nome="Cliente Cidades",
        email="cliente.cidades@teste.local",
        senha_hash=get_password_hash("senha-teste-cliente"),
        is_admin=False,
    )
    db_session.add_all([admin, cliente])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(cliente)
    return {"admin": admin, "cliente": cliente}


@pytest.fixture
def admin_headers(usuarios_cidades_admin):
    token = create_access_token(usuarios_cidades_admin["admin"].id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def cliente_headers(usuarios_cidades_admin):
    token = create_access_token(usuarios_cidades_admin["cliente"].id)
    return {"Authorization": f"Bearer {token}"}


def test_criar_cidade_sem_autenticacao_e_rejeitada(client):
    response = client.post("/api/v1/cidades", json={"nome": "Fortaleza"})

    assert response.status_code in (401, 403)
    assert "detail" in response.json()


def test_criar_cidade_com_token_invalido_retorna_401(client):
    response = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza"},
        headers={"Authorization": "Bearer token-invalido"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_criar_cidade_com_token_expirado_retorna_401(
    client, usuarios_cidades_admin
):
    token_expirado = create_access_token(
        usuarios_cidades_admin["admin"].id,
        expires_delta=timedelta(minutes=-5),
    )

    response = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza"},
        headers={"Authorization": f"Bearer {token_expirado}"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_criar_cidade_com_usuario_comum_retorna_403(client, cliente_headers):
    response = client.post(
        "/api/v1/cidades",
        json={"nome": "Cidade Proibida"},
        headers=cliente_headers,
    )

    assert response.status_code == 403
    assert "detail" in response.json()

    listagem = client.get("/api/v1/cidades")
    assert listagem.status_code == 200
    assert all(
        cidade["nome"] != "Cidade Proibida" for cidade in listagem.json()
    )


def test_criar_cidade_como_admin_retorna_201(client, admin_headers):
    limite = {
        "type": "Polygon",
        "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]],
    }
    response = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza", "limite_territorial": limite},
        headers=admin_headers,
    )

    assert response.status_code == 201
    dados = response.json()
    assert uuid.UUID(dados["id"])
    assert dados["nome"] == "Fortaleza"
    assert dados["limite_territorial"] == limite


def test_criar_cidade_duplicada_como_admin_retorna_409(client, admin_headers):
    primeira = client.post(
        "/api/v1/cidades",
        json={"nome": "Fortaleza"},
        headers=admin_headers,
    )
    assert primeira.status_code == 201

    segunda = client.post(
        "/api/v1/cidades",
        json={"nome": "  Fortaleza  "},
        headers=admin_headers,
    )
    assert segunda.status_code == 409
    assert "detail" in segunda.json()


@pytest.mark.parametrize("nome", ["", "   "])
def test_criar_cidade_nome_invalido_como_admin_retorna_422(
    client, admin_headers, nome
):
    response = client.post(
        "/api/v1/cidades",
        json={"nome": nome},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert "detail" in response.json()


def test_listar_cidades_permanece_publico(client, admin_headers):
    criacao = client.post(
        "/api/v1/cidades",
        json={"nome": "Aquiraz"},
        headers=admin_headers,
    )
    assert criacao.status_code == 201
    cidade_id = criacao.json()["id"]

    listagem = client.get("/api/v1/cidades")
    assert listagem.status_code == 200
    assert any(
        cidade["id"] == cidade_id and cidade["nome"] == "Aquiraz"
        for cidade in listagem.json()
    )
