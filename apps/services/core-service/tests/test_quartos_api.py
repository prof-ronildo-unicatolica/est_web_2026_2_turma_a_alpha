from decimal import Decimal

import pytest

from app.core.security import get_password_hash
from app.models.usuario import Usuario
from app.services.hotel_service import CidadeService, HotelService
from app.services.quarto_service import QuartoService


@pytest.fixture
def usuarios_api(db_session):
    admin = Usuario(
        nome="Admin Quartos",
        email="admin.quartos@hotel.com",
        senha_hash=get_password_hash("admin123"),
        is_admin=True,
    )
    cliente = Usuario(
        nome="Cliente Quartos",
        email="cliente.quartos@hotel.com",
        senha_hash=get_password_hash("cliente123"),
        is_admin=False,
    )

    db_session.add_all([admin, cliente])
    db_session.commit()

    return {
        "admin": admin,
        "cliente": cliente,
    }


def obter_token(client, email, senha):
    resposta = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "senha": senha,
        },
    )

    assert resposta.status_code == 200

    return resposta.json()["access_token"]


def criar_hotel(db_session):
    cidade = CidadeService(db_session).criar(
        "Fortaleza Quartos API"
    )

    return HotelService(db_session).criar(
        nome="Hotel Quartos API",
        cidade_id=cidade.id,
    )


def test_listar_quartos_e_publico(client):
    response = client.get("/api/v1/quartos")

    assert response.status_code == 200
    assert response.json() == []


def test_criar_quarto_sem_autenticacao_e_bloqueado(
    client,
    db_session,
):
    hotel = criar_hotel(db_session)

    response = client.post(
        "/api/v1/quartos",
        json={
            "hotel_id": str(hotel.id),
            "numero": "101",
            "tipo": "Casal",
            "preco_diaria": "250.00",
            "max_adultos": 2,
            "max_criancas": 1,
        },
    )

    assert response.status_code in (401, 403)


def test_cliente_nao_pode_criar_quarto(
    client,
    db_session,
    usuarios_api,
):
    hotel = criar_hotel(db_session)

    token = obter_token(
        client,
        "cliente.quartos@hotel.com",
        "cliente123",
    )

    response = client.post(
        "/api/v1/quartos",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "hotel_id": str(hotel.id),
            "numero": "101",
            "tipo": "Casal",
            "preco_diaria": "250.00",
            "max_adultos": 2,
            "max_criancas": 1,
        },
    )

    assert response.status_code == 403


def test_admin_pode_criar_quarto(
    client,
    db_session,
    usuarios_api,
):
    hotel = criar_hotel(db_session)

    token = obter_token(
        client,
        "admin.quartos@hotel.com",
        "admin123",
    )

    response = client.post(
        "/api/v1/quartos",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "hotel_id": str(hotel.id),
            "numero": "101",
            "tipo": "Casal",
            "preco_diaria": "250.00",
            "max_adultos": 2,
            "max_criancas": 1,
        },
    )

    assert response.status_code == 201

    dados = response.json()

    assert dados["hotel_id"] == str(hotel.id)
    assert dados["numero"] == "101"
    assert dados["tipo"] == "Casal"
    assert Decimal(dados["preco_diaria"]) == Decimal("250.00")
    assert dados["max_adultos"] == 2
    assert dados["max_criancas"] == 1


def test_criar_quarto_hotel_inexistente_retorna_404(
    client,
    usuarios_api,
):
    from uuid import uuid4

    token = obter_token(
        client,
        "admin.quartos@hotel.com",
        "admin123",
    )

    response = client.post(
        "/api/v1/quartos",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "hotel_id": str(uuid4()),
            "numero": "101",
            "tipo": "Casal",
            "preco_diaria": "250.00",
            "max_adultos": 2,
        },
    )

    assert response.status_code == 404


def test_listar_quartos_filtra_por_hotel(
    client,
    db_session,
):
    cidade = CidadeService(db_session).criar(
        "Cidade Filtro Quartos"
    )

    hotel_a = HotelService(db_session).criar(
        "Hotel A",
        cidade.id,
    )
    hotel_b = HotelService(db_session).criar(
        "Hotel B",
        cidade.id,
    )

    service = QuartoService(db_session)

    service.criar(
        hotel_a.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )
    service.criar(
        hotel_a.id,
        "102",
        "Familia",
        Decimal("300.00"),
        3,
        1,
    )
    service.criar(
        hotel_b.id,
        "201",
        "Casal",
        Decimal("180.00"),
        2,
    )

    response = client.get(
        "/api/v1/quartos",
        params={"hotel_id": str(hotel_a.id)},
    )

    assert response.status_code == 200

    quartos = response.json()

    assert len(quartos) == 2
    assert {quarto["numero"] for quarto in quartos} == {
        "101",
        "102",
    }


def test_consultar_quarto_por_id(
    client,
    db_session,
):
    hotel = criar_hotel(db_session)

    quarto = QuartoService(db_session).criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    response = client.get(
        f"/api/v1/quartos/{quarto.id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(quarto.id)
    assert response.json()["numero"] == "101"


def test_consultar_quarto_inexistente_retorna_404(client):
    from uuid import uuid4

    response = client.get(
        f"/api/v1/quartos/{uuid4()}"
    )

    assert response.status_code == 404


def test_admin_pode_atualizar_quarto(
    client,
    db_session,
    usuarios_api,
):
    hotel = criar_hotel(db_session)

    quarto = QuartoService(db_session).criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    token = obter_token(
        client,
        "admin.quartos@hotel.com",
        "admin123",
    )

    response = client.patch(
        f"/api/v1/quartos/{quarto.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "numero": "102",
            "preco_diaria": "350.00",
        },
    )

    assert response.status_code == 200

    dados = response.json()

    assert dados["numero"] == "102"
    assert Decimal(dados["preco_diaria"]) == Decimal("350.00")
    assert dados["tipo"] == "Casal"


def test_cliente_nao_pode_atualizar_quarto(
    client,
    db_session,
    usuarios_api,
):
    hotel = criar_hotel(db_session)

    quarto = QuartoService(db_session).criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    token = obter_token(
        client,
        "cliente.quartos@hotel.com",
        "cliente123",
    )

    response = client.patch(
        f"/api/v1/quartos/{quarto.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"numero": "102"},
    )

    assert response.status_code == 403


def test_admin_pode_excluir_quarto(
    client,
    db_session,
    usuarios_api,
):
    hotel = criar_hotel(db_session)

    quarto = QuartoService(db_session).criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    token = obter_token(
        client,
        "admin.quartos@hotel.com",
        "admin123",
    )

    response = client.delete(
        f"/api/v1/quartos/{quarto.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 204

    consulta = client.get(
        f"/api/v1/quartos/{quarto.id}"
    )

    assert consulta.status_code == 404


def test_cliente_nao_pode_excluir_quarto(
    client,
    db_session,
    usuarios_api,
):
    hotel = criar_hotel(db_session)

    quarto = QuartoService(db_session).criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    token = obter_token(
        client,
        "cliente.quartos@hotel.com",
        "cliente123",
    )

    response = client.delete(
        f"/api/v1/quartos/{quarto.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403

    consulta = client.get(
        f"/api/v1/quartos/{quarto.id}"
    )

    assert consulta.status_code == 200
