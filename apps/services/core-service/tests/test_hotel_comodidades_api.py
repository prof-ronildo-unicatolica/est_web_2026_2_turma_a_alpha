import uuid
from datetime import timedelta

import pytest

from app.core.security import create_access_token, get_password_hash
from app.models.usuario import Usuario
from app.services.comodidade_service import ComodidadeService
from app.services.hotel_comodidade_service import HotelComodidadeService
from app.services.hotel_service import CidadeService, HotelService


@pytest.fixture
def usuarios_hotel_comodidades(db_session):
    admin = Usuario(
        nome="Admin Hotel Comodidades",
        email="admin.hotel.comodidades@teste.local",
        senha_hash=get_password_hash("senha-teste-admin"),
        is_admin=True,
    )
    cliente = Usuario(
        nome="Cliente Hotel Comodidades",
        email="cliente.hotel.comodidades@teste.local",
        senha_hash=get_password_hash("senha-teste-cliente"),
        is_admin=False,
    )
    db_session.add_all([admin, cliente])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(cliente)
    return {"admin": admin, "cliente": cliente}


@pytest.fixture
def admin_headers(usuarios_hotel_comodidades):
    token = create_access_token(usuarios_hotel_comodidades["admin"].id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def cliente_headers(usuarios_hotel_comodidades):
    token = create_access_token(usuarios_hotel_comodidades["cliente"].id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def hotel_teste(db_session):
    cidade = CidadeService(db_session).criar("Fortaleza")
    return HotelService(db_session).criar("Hotel Central", cidade.id)


@pytest.fixture
def comodidade_teste(db_session):
    return ComodidadeService(db_session).criar("Wi-Fi")


def test_listar_comodidades_do_hotel_e_publico(
    client, db_session, hotel_teste, comodidade_teste
):
    piscina = ComodidadeService(db_session).criar("Piscina")
    service = HotelComodidadeService(db_session)
    service.associar(hotel_teste.id, comodidade_teste.id)
    service.associar(hotel_teste.id, piscina.id)

    response = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")

    assert response.status_code == 200
    assert [c["nome"] for c in response.json()] == ["Piscina", "Wi-Fi"]


def test_admin_pode_associar_comodidade_ao_hotel(
    client, admin_headers, hotel_teste, comodidade_teste
):
    response = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers=admin_headers,
    )

    assert response.status_code == 201
    dados = response.json()
    assert dados["id"] == str(comodidade_teste.id)
    assert dados["nome"] == "Wi-Fi"

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert listagem.status_code == 200
    assert listagem.json() == [dados]


def test_associar_multiplas_comodidades_e_mesma_comodidade_em_outro_hotel(
    client, db_session, admin_headers, hotel_teste, comodidade_teste
):
    hotel_b = HotelService(db_session).criar(
        "Hotel Praia", hotel_teste.cidade_id
    )
    piscina = ComodidadeService(db_session).criar("Piscina")

    resp1 = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers=admin_headers,
    )
    resp2 = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(piscina.id)},
        headers=admin_headers,
    )
    resp3 = client.post(
        f"/api/v1/hoteis/{hotel_b.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers=admin_headers,
    )

    assert resp1.status_code == 201
    assert resp2.status_code == 201
    assert resp3.status_code == 201

    lista_a = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    lista_b = client.get(f"/api/v1/hoteis/{hotel_b.id}/comodidades")

    assert [c["nome"] for c in lista_a.json()] == ["Piscina", "Wi-Fi"]
    assert [c["nome"] for c in lista_b.json()] == ["Wi-Fi"]


def test_associar_duplicada_retorna_409_e_nao_altera_vinculos(
    client, admin_headers, hotel_teste, comodidade_teste
):
    primeira = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers=admin_headers,
    )
    segunda = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers=admin_headers,
    )

    assert primeira.status_code == 201
    assert segunda.status_code == 409
    assert "detail" in segunda.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert len(listagem.json()) == 1


def test_associar_hotel_inexistente_retorna_404(
    client, admin_headers, comodidade_teste
):
    response = client.post(
        f"/api/v1/hoteis/{uuid.uuid4()}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert "detail" in response.json()


def test_associar_comodidade_inexistente_retorna_404(
    client, admin_headers, hotel_teste
):
    response = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(uuid.uuid4())},
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert "detail" in response.json()


def test_listar_hotel_inexistente_retorna_404(client):
    response = client.get(f"/api/v1/hoteis/{uuid.uuid4()}/comodidades")

    assert response.status_code == 404
    assert "detail" in response.json()


@pytest.mark.parametrize(
    ("metodo", "url", "payload"),
    [
        (
            "post",
            "/api/v1/hoteis/id-invalido/comodidades",
            {"comodidade_id": str(uuid.uuid4())},
        ),
        (
            "post",
            f"/api/v1/hoteis/{uuid.uuid4()}/comodidades",
            {"comodidade_id": "id-invalido"},
        ),
        (
            "get",
            "/api/v1/hoteis/id-invalido/comodidades",
            None,
        ),
        (
            "delete",
            f"/api/v1/hoteis/id-invalido/comodidades/{uuid.uuid4()}",
            None,
        ),
        (
            "delete",
            f"/api/v1/hoteis/{uuid.uuid4()}/comodidades/id-invalido",
            None,
        ),
    ],
)
def test_identificadores_invalidos_retornam_422(
    client, admin_headers, metodo, url, payload
):
    headers = admin_headers if metodo != "get" else None
    kwargs = {"headers": headers}
    if payload is not None:
        kwargs["json"] = payload

    response = getattr(client, metodo)(url, **kwargs)

    assert response.status_code == 422


def test_associar_sem_autenticacao_e_bloqueado_e_nao_altera_vinculos(
    client, hotel_teste, comodidade_teste
):
    response = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
    )

    assert response.status_code in (401, 403)
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert listagem.json() == []


def test_associar_com_usuario_comum_retorna_403_e_nao_altera_vinculos(
    client, cliente_headers, hotel_teste, comodidade_teste
):
    response = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers=cliente_headers,
    )

    assert response.status_code == 403
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert listagem.json() == []


def test_associar_com_token_invalido_retorna_401_e_nao_altera_vinculos(
    client, hotel_teste, comodidade_teste
):
    response = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers={"Authorization": "Bearer token-invalido"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert listagem.json() == []


def test_associar_com_token_expirado_retorna_401_e_nao_altera_vinculos(
    client, usuarios_hotel_comodidades, hotel_teste, comodidade_teste
):
    token_expirado = create_access_token(
        usuarios_hotel_comodidades["admin"].id,
        expires_delta=timedelta(minutes=-5),
    )

    response = client.post(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades",
        json={"comodidade_id": str(comodidade_teste.id)},
        headers={"Authorization": f"Bearer {token_expirado}"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert listagem.json() == []


def test_admin_pode_remover_vinculo_sem_excluir_hotel_ou_comodidade(
    client, db_session, admin_headers, hotel_teste, comodidade_teste
):
    HotelComodidadeService(db_session).associar(
        hotel_teste.id, comodidade_teste.id
    )

    response = client.delete(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades/{comodidade_teste.id}",
        headers=admin_headers,
    )

    assert response.status_code == 204

    listagem_vinculos = client.get(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades"
    )
    assert listagem_vinculos.status_code == 200
    assert listagem_vinculos.json() == []

    hoteis = client.get("/api/v1/hoteis")
    assert any(h["id"] == str(hotel_teste.id) for h in hoteis.json())

    comodidades = client.get("/api/v1/comodidades")
    assert any(
        c["id"] == str(comodidade_teste.id) for c in comodidades.json()
    )


def test_remover_associacao_inexistente_retorna_404(
    client, admin_headers, hotel_teste, comodidade_teste
):
    response = client.delete(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades/{comodidade_teste.id}",
        headers=admin_headers,
    )

    assert response.status_code == 404
    assert "detail" in response.json()


def test_remover_com_hotel_ou_comodidade_inexistente_retorna_404(
    client, admin_headers, hotel_teste, comodidade_teste
):
    resp_hotel = client.delete(
        f"/api/v1/hoteis/{uuid.uuid4()}/comodidades/{comodidade_teste.id}",
        headers=admin_headers,
    )
    resp_comodidade = client.delete(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades/{uuid.uuid4()}",
        headers=admin_headers,
    )

    assert resp_hotel.status_code == 404
    assert resp_comodidade.status_code == 404


def test_remover_sem_autenticacao_e_bloqueado_e_preserva_vinculo(
    client, db_session, hotel_teste, comodidade_teste
):
    HotelComodidadeService(db_session).associar(
        hotel_teste.id, comodidade_teste.id
    )

    response = client.delete(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades/{comodidade_teste.id}"
    )

    assert response.status_code in (401, 403)
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert [c["id"] for c in listagem.json()] == [str(comodidade_teste.id)]


def test_remover_com_usuario_comum_retorna_403_e_preserva_vinculo(
    client, db_session, cliente_headers, hotel_teste, comodidade_teste
):
    HotelComodidadeService(db_session).associar(
        hotel_teste.id, comodidade_teste.id
    )

    response = client.delete(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades/{comodidade_teste.id}",
        headers=cliente_headers,
    )

    assert response.status_code == 403
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert [c["id"] for c in listagem.json()] == [str(comodidade_teste.id)]


def test_remover_com_token_invalido_retorna_401_e_preserva_vinculo(
    client, db_session, hotel_teste, comodidade_teste
):
    HotelComodidadeService(db_session).associar(
        hotel_teste.id, comodidade_teste.id
    )

    response = client.delete(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades/{comodidade_teste.id}",
        headers={"Authorization": "Bearer token-invalido"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert [c["id"] for c in listagem.json()] == [str(comodidade_teste.id)]


def test_remover_com_token_expirado_retorna_401_e_preserva_vinculo(
    client,
    db_session,
    usuarios_hotel_comodidades,
    hotel_teste,
    comodidade_teste,
):
    HotelComodidadeService(db_session).associar(
        hotel_teste.id, comodidade_teste.id
    )
    token_expirado = create_access_token(
        usuarios_hotel_comodidades["admin"].id,
        expires_delta=timedelta(minutes=-5),
    )

    response = client.delete(
        f"/api/v1/hoteis/{hotel_teste.id}/comodidades/{comodidade_teste.id}",
        headers={"Authorization": f"Bearer {token_expirado}"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()

    listagem = client.get(f"/api/v1/hoteis/{hotel_teste.id}/comodidades")
    assert [c["id"] for c in listagem.json()] == [str(comodidade_teste.id)]
