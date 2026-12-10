import uuid
from datetime import timedelta

import pytest

from app.core.security import create_access_token, get_password_hash
from app.models.usuario import Usuario
from app.services.hotel_service import CidadeService


@pytest.fixture
def usuarios_hoteis_admin(db_session):
    """Cria usuarios admin e cliente isolados para os testes de hoteis."""
    admin = Usuario(
        nome="Admin Hoteis",
        email="admin.hoteis@teste.local",
        senha_hash=get_password_hash("senha-teste-admin"),
        is_admin=True,
    )
    cliente = Usuario(
        nome="Cliente Hoteis",
        email="cliente.hoteis@teste.local",
        senha_hash=get_password_hash("senha-teste-cliente"),
        is_admin=False,
    )
    db_session.add_all([admin, cliente])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(cliente)
    return {"admin": admin, "cliente": cliente}


@pytest.fixture
def admin_headers(usuarios_hoteis_admin):
    token = create_access_token(usuarios_hoteis_admin["admin"].id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def cliente_headers(usuarios_hoteis_admin):
    token = create_access_token(usuarios_hoteis_admin["cliente"].id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def cidade_existente(db_session):
    return CidadeService(db_session).criar("Fortaleza")


def test_criar_hotel_sem_autenticacao_e_rejeitada(client, cidade_existente):
    response = client.post(
        "/api/v1/hoteis",
        json={"nome": "Hotel Beira Mar", "cidade_id": str(cidade_existente.id)},
    )

    assert response.status_code in (401, 403)
    assert "detail" in response.json()


def test_criar_hotel_com_token_invalido_retorna_401(client, cidade_existente):
    response = client.post(
        "/api/v1/hoteis",
        json={"nome": "Hotel Beira Mar", "cidade_id": str(cidade_existente.id)},
        headers={"Authorization": "Bearer token-invalido"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_criar_hotel_com_token_expirado_retorna_401(
    client, usuarios_hoteis_admin, cidade_existente
):
    token_expirado = create_access_token(
        usuarios_hoteis_admin["admin"].id,
        expires_delta=timedelta(minutes=-5),
    )

    response = client.post(
        "/api/v1/hoteis",
        json={"nome": "Hotel Beira Mar", "cidade_id": str(cidade_existente.id)},
        headers={"Authorization": f"Bearer {token_expirado}"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_criar_hotel_com_usuario_comum_retorna_403(
    client, cliente_headers, cidade_existente
):
    response = client.post(
        "/api/v1/hoteis",
        json={"nome": "Hotel Proibido", "cidade_id": str(cidade_existente.id)},
        headers=cliente_headers,
    )

    assert response.status_code == 403
    assert "detail" in response.json()

    listagem = client.get("/api/v1/hoteis")
    assert listagem.status_code == 200
    assert all(hotel["nome"] != "Hotel Proibido" for hotel in listagem.json())


def test_criar_hotel_como_admin_retorna_201(
    client, admin_headers, cidade_existente
):
    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Beira Mar",
            "cidade_id": str(cidade_existente.id),
            "categoria_estrelas": 4,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    dados = response.json()
    assert uuid.UUID(dados["id"])
    assert dados["nome"] == "Hotel Beira Mar"
    assert dados["categoria_estrelas"] == 4
    assert dados["cidade"]["id"] == str(cidade_existente.id)
    assert dados["cidade"]["nome"] == "Fortaleza"


def test_criar_hotel_cidade_inexistente_como_admin_retorna_404(
    client, admin_headers
):
    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Sem Cidade",
            "cidade_id": str(uuid.uuid4()),
        },
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert "detail" in response.json()


@pytest.mark.parametrize("nome", ["", "   "])
def test_criar_hotel_nome_invalido_como_admin_retorna_422(
    client, admin_headers, cidade_existente, nome
):
    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": nome,
            "cidade_id": str(cidade_existente.id),
        },
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert "detail" in response.json()


def test_listar_hoteis_permanece_publico_e_filtra_por_cidade(
    client, db_session, admin_headers
):
    cidade_service = CidadeService(db_session)
    fortaleza = cidade_service.criar("Fortaleza")
    aquiraz = cidade_service.criar("Aquiraz")

    resp_a = client.post(
        "/api/v1/hoteis",
        json={"nome": "Hotel Fortaleza", "cidade_id": str(fortaleza.id)},
        headers=admin_headers,
    )
    resp_b = client.post(
        "/api/v1/hoteis",
        json={"nome": "Resort Aquiraz", "cidade_id": str(aquiraz.id)},
        headers=admin_headers,
    )
    assert resp_a.status_code == 201
    assert resp_b.status_code == 201

    listagem = client.get("/api/v1/hoteis")
    assert listagem.status_code == 200
    assert {h["nome"] for h in listagem.json()} == {
        "Hotel Fortaleza",
        "Resort Aquiraz",
    }

    filtrado = client.get(
        "/api/v1/hoteis",
        params={"cidade_id": str(aquiraz.id)},
    )
    assert filtrado.status_code == 200
    hoteis_aquiraz = filtrado.json()
    assert len(hoteis_aquiraz) == 1
    assert hoteis_aquiraz[0]["nome"] == "Resort Aquiraz"
    assert hoteis_aquiraz[0]["cidade"]["id"] == str(aquiraz.id)

    inexistente = client.get(
        "/api/v1/hoteis",
        params={"cidade_id": str(uuid.uuid4())},
    )
    assert inexistente.status_code == 404
