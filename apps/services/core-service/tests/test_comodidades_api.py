import uuid

import pytest

from app.core.security import get_password_hash
from app.models.usuario import Usuario


@pytest.fixture
def usuarios_comodidades(db_session):
    admin = Usuario(
        nome="Admin Comodidades",
        email="admin.comodidades@teste.com",
        senha_hash=get_password_hash("senha-admin-teste"),
        is_admin=True,
    )
    usuario = Usuario(
        nome="Usuario Comodidades",
        email="usuario.comodidades@teste.com",
        senha_hash=get_password_hash("senha-usuario-teste"),
        is_admin=False,
    )

    db_session.add_all([admin, usuario])
    db_session.commit()


def obter_token(client, email, senha):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "senha": senha},
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_listar_comodidades_sem_autenticacao(client):
    response = client.get("/api/v1/comodidades")

    assert response.status_code == 200
    assert response.json() == []


def test_cadastrar_comodidade_sem_autenticacao(client):
    response = client.post(
        "/api/v1/comodidades",
        json={"nome": "Wi-Fi"},
    )

    assert response.status_code in (401, 403)


def test_usuario_comum_nao_pode_cadastrar(
    client, usuarios_comodidades
):
    token = obter_token(
        client,
        "usuario.comodidades@teste.com",
        "senha-usuario-teste",
    )

    response = client.post(
        "/api/v1/comodidades",
        headers={"Authorization": f"Bearer {token}"},
        json={"nome": "Wi-Fi"},
    )

    assert response.status_code == 403


def test_admin_pode_cadastrar_comodidade(
    client, usuarios_comodidades
):
    token = obter_token(
        client,
        "admin.comodidades@teste.com",
        "senha-admin-teste",
    )

    response = client.post(
        "/api/v1/comodidades",
        headers={"Authorization": f"Bearer {token}"},
        json={"nome": "  Piscina  "},
    )

    assert response.status_code == 201

    dados = response.json()
    assert uuid.UUID(dados["id"])
    assert dados["nome"] == "Piscina"


def test_comodidade_duplicada_retorna_409(
    client, usuarios_comodidades
):
    token = obter_token(
        client,
        "admin.comodidades@teste.com",
        "senha-admin-teste",
    )
    headers = {"Authorization": f"Bearer {token}"}

    primeira = client.post(
        "/api/v1/comodidades",
        headers=headers,
        json={"nome": "Wi-Fi"},
    )
    segunda = client.post(
        "/api/v1/comodidades",
        headers=headers,
        json={"nome": "  Wi-Fi  "},
    )

    assert primeira.status_code == 201
    assert segunda.status_code == 409


@pytest.mark.parametrize("nome", ["", "   "])
def test_nome_invalido_retorna_422(
    client, usuarios_comodidades, nome
):
    token = obter_token(
        client,
        "admin.comodidades@teste.com",
        "senha-admin-teste",
    )

    response = client.post(
        "/api/v1/comodidades",
        headers={"Authorization": f"Bearer {token}"},
        json={"nome": nome},
    )

    assert response.status_code == 422


def test_listagem_retorna_comodidade_cadastrada(
    client, usuarios_comodidades
):
    token = obter_token(
        client,
        "admin.comodidades@teste.com",
        "senha-admin-teste",
    )

    criacao = client.post(
        "/api/v1/comodidades",
        headers={"Authorization": f"Bearer {token}"},
        json={"nome": "Estacionamento"},
    )

    assert criacao.status_code == 201

    response = client.get("/api/v1/comodidades")

    assert response.status_code == 200
    assert response.json()[0]["nome"] == "Estacionamento"
