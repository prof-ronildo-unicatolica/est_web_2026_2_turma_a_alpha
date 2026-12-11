import asyncio
import logging
import uuid
from decimal import Decimal

import pytest

from app.core.database import get_mongo_db
from app.core.security import create_access_token, get_password_hash
from app.main import app
from app.models.usuario import Usuario
from app.repositories.catalogo_mongo_repository import (
    CATALOGO_HOTEIS_COLLECTION,
    CatalogoMongoRepository,
)
from app.repositories.hotel_repository import HotelRepository
from app.services.catalogo_projecao_service import (
    CatalogoProjecaoService,
    SincronizacaoCatalogoError,
    inicializar_indices_catalogo,
)
from app.services.comodidade_service import ComodidadeService
from app.services.hotel_comodidade_service import HotelComodidadeService
from app.services.hotel_service import CidadeService, HotelService
from app.services.quarto_service import QuartoService


class _MongoIndisponivelCollection:
    async def create_index(self, field: str):
        raise RuntimeError("MongoDB indisponivel")

    async def replace_one(self, filtro, replacement, upsert=False):
        raise RuntimeError("MongoDB indisponivel")

    async def delete_one(self, filtro):
        raise RuntimeError("MongoDB indisponivel")

    async def delete_many(self, filtro):
        raise RuntimeError("MongoDB indisponivel")


class _MongoIndisponivelDatabase:
    def __getitem__(self, name: str):
        return _MongoIndisponivelCollection()


@pytest.fixture
def admin_headers(db_session):
    admin = Usuario(
        nome="Admin Catalogo",
        email="admin.catalogo@teste.local",
        senha_hash=get_password_hash("senha-admin-catalogo"),
        is_admin=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    token = create_access_token(admin.id)
    return {"Authorization": f"Bearer {token}"}


def test_geracao_inicial_da_projecao_preserva_hotel_e_cidade(
    db_session, mongo_db
):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel = HotelService(db_session).criar(
        nome="Hotel Beira Mar",
        cidade_id=cidade.id,
        categoria_estrelas=5,
    )

    service = CatalogoProjecaoService(db_session, mongo_db)
    documento = asyncio.run(service.sincronizar_hotel(hotel.id))

    assert documento is not None
    assert documento["_id"] == str(hotel.id)
    assert documento["hotel_id"] == str(hotel.id)
    assert documento["nome"] == "Hotel Beira Mar"
    assert documento["categoria_estrelas"] == 5
    assert documento["cidade"] == {
        "cidade_id": str(cidade.id),
        "nome": "Fortaleza",
    }
    assert documento["quartos"] == []
    assert documento["comodidades"] == []

    salvo = asyncio.run(
        CatalogoMongoRepository(mongo_db).get_by_hotel_id(str(hotel.id))
    )
    assert salvo == documento


def test_inclui_quartos_vinculados_com_preco_e_capacidades_corretos(
    db_session, mongo_db
):
    cidade = CidadeService(db_session).criar("Quixada")
    hotel = HotelService(db_session).criar(
        nome="Hotel Central",
        cidade_id=cidade.id,
        categoria_estrelas=4,
    )
    quarto_service = QuartoService(db_session)
    q202 = quarto_service.criar(
        hotel_id=hotel.id,
        numero="202",
        tipo="Suite Familia",
        preco_diaria=Decimal("450.50"),
        max_adultos=4,
        max_criancas=2,
    )
    q101 = quarto_service.criar(
        hotel_id=hotel.id,
        numero="101",
        tipo="Casal Standard",
        preco_diaria=Decimal("250.00"),
        max_adultos=2,
        max_criancas=1,
    )

    service = CatalogoProjecaoService(db_session, mongo_db)
    documento = asyncio.run(service.sincronizar_hotel(hotel.id))

    assert documento is not None
    assert documento["quartos"] == [
        {
            "quarto_id": str(q101.id),
            "numero": "101",
            "tipo": "Casal Standard",
            "preco_diaria": 250.0,
            "max_adultos": 2,
            "max_criancas": 1,
        },
        {
            "quarto_id": str(q202.id),
            "numero": "202",
            "tipo": "Suite Familia",
            "preco_diaria": 450.5,
            "max_adultos": 4,
            "max_criancas": 2,
        },
    ]
    assert isinstance(documento["quartos"][0]["preco_diaria"], float)
    assert isinstance(documento["quartos"][0]["max_adultos"], int)
    assert isinstance(documento["quartos"][0]["max_criancas"], int)


def test_projecao_inclui_comodidades_vinculadas_ordenadas(db_session, mongo_db):
    cidade = CidadeService(db_session).criar("Aquiraz")
    hotel = HotelService(db_session).criar("Resort Praia", cidade.id, 5)
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    piscina = ComodidadeService(db_session).criar("Piscina")

    vinculo_service = HotelComodidadeService(db_session)
    vinculo_service.associar(hotel.id, wifi.id)
    vinculo_service.associar(hotel.id, piscina.id)

    service = CatalogoProjecaoService(db_session, mongo_db)
    documento = asyncio.run(service.sincronizar_hotel(hotel.id))

    assert documento is not None
    assert documento["comodidades"] == ["Piscina", "Wi-Fi"]


def test_sincronizacao_apos_criacao_de_hotel_via_api(
    client, db_session, mongo_db, admin_headers
):
    cidade = CidadeService(db_session).criar("Fortaleza")

    response = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Sincronizado",
            "cidade_id": str(cidade.id),
            "categoria_estrelas": 4,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    hotel_id = response.json()["id"]

    docs = asyncio.run(CatalogoMongoRepository(mongo_db).list_all())
    assert len(docs) == 1
    assert docs[0]["_id"] == hotel_id
    assert docs[0]["nome"] == "Hotel Sincronizado"
    assert docs[0]["categoria_estrelas"] == 4
    assert docs[0]["cidade"] == {
        "cidade_id": str(cidade.id),
        "nome": "Fortaleza",
    }
    assert docs[0]["quartos"] == []


def test_sincronizacao_apos_criacao_e_atualizacao_de_quarto_via_api(
    client, db_session, mongo_db, admin_headers
):
    cidade = CidadeService(db_session).criar("Fortaleza")
    resp_hotel = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Quartos Sync",
            "cidade_id": str(cidade.id),
            "categoria_estrelas": 5,
        },
        headers=admin_headers,
    )
    assert resp_hotel.status_code == 201
    hotel_id = resp_hotel.json()["id"]

    resp_quarto = client.post(
        "/api/v1/quartos",
        json={
            "hotel_id": hotel_id,
            "numero": "101",
            "tipo": "Casal",
            "preco_diaria": "280.00",
            "max_adultos": 2,
            "max_criancas": 1,
        },
        headers=admin_headers,
    )
    assert resp_quarto.status_code == 201
    quarto_id = resp_quarto.json()["id"]

    repo = CatalogoMongoRepository(mongo_db)
    docs_pos_criacao = asyncio.run(repo.list_all())
    assert len(docs_pos_criacao) == 1
    assert len(docs_pos_criacao[0]["quartos"]) == 1
    assert docs_pos_criacao[0]["quartos"][0]["preco_diaria"] == 280.0

    resp_patch = client.patch(
        f"/api/v1/quartos/{quarto_id}",
        json={
            "tipo": "Casal Luxo",
            "preco_diaria": "399.90",
            "max_adultos": 3,
            "max_criancas": 2,
        },
        headers=admin_headers,
    )
    assert resp_patch.status_code == 200

    docs_pos_update = asyncio.run(repo.list_all())
    assert len(docs_pos_update) == 1
    assert docs_pos_update[0]["quartos"] == [
        {
            "quarto_id": quarto_id,
            "numero": "101",
            "tipo": "Casal Luxo",
            "preco_diaria": 399.9,
            "max_adultos": 3,
            "max_criancas": 2,
        }
    ]


def test_remocao_de_quarto_via_api_e_refletida_na_projecao(
    client, db_session, mongo_db, admin_headers
):
    cidade = CidadeService(db_session).criar("Sobral")
    hotel = HotelService(db_session).criar("Hotel Remocao", cidade.id, 3)

    resp_q1 = client.post(
        "/api/v1/quartos",
        json={
            "hotel_id": str(hotel.id),
            "numero": "101",
            "tipo": "Solteiro",
            "preco_diaria": "150.00",
            "max_adultos": 1,
            "max_criancas": 0,
        },
        headers=admin_headers,
    )
    resp_q2 = client.post(
        "/api/v1/quartos",
        json={
            "hotel_id": str(hotel.id),
            "numero": "102",
            "tipo": "Casal",
            "preco_diaria": "220.00",
            "max_adultos": 2,
            "max_criancas": 1,
        },
        headers=admin_headers,
    )
    assert resp_q1.status_code == 201
    assert resp_q2.status_code == 201

    q1_id = resp_q1.json()["id"]
    q2_id = resp_q2.json()["id"]

    resp_del = client.delete(
        f"/api/v1/quartos/{q1_id}",
        headers=admin_headers,
    )
    assert resp_del.status_code == 204

    doc = asyncio.run(
        CatalogoMongoRepository(mongo_db).get_by_hotel_id(str(hotel.id))
    )
    assert doc is not None
    assert [q["quarto_id"] for q in doc["quartos"]] == [q2_id]


def test_reconstrucao_sem_duplicacoes_remove_orfaos_e_preserva_outras_colecoes(
    db_session, mongo_db
):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel_a = HotelService(db_session).criar("Hotel A", cidade.id, 4)
    hotel_b = HotelService(db_session).criar("Hotel B", cidade.id, 5)
    QuartoService(db_session).criar(
        hotel_a.id, "101", "Casal", Decimal("200.00"), 2, 0
    )

    # Simula documento orfao na colecao do catalogo e dado em outra colecao
    orfao_id = str(uuid.uuid4())
    asyncio.run(
        mongo_db[CATALOGO_HOTEIS_COLLECTION].replace_one(
            {"_id": orfao_id},
            {"_id": orfao_id, "nome": "Hotel Orfao"},
            upsert=True,
        )
    )
    asyncio.run(
        mongo_db["users"].replace_one(
            {"_id": "admin-seed"},
            {"_id": "admin-seed", "email": "admin@hotel.com"},
            upsert=True,
        )
    )

    service = CatalogoProjecaoService(db_session, mongo_db)
    resultado = asyncio.run(service.reconstruir_catalogo())

    assert resultado.total_hoteis == 2
    assert resultado.sincronizados == 2
    assert resultado.removidos == 1

    docs = asyncio.run(CatalogoMongoRepository(mongo_db).list_all())
    assert [d["_id"] for d in docs] == [str(hotel_a.id), str(hotel_b.id)]
    assert len(docs[0]["quartos"]) == 1
    assert docs[1]["quartos"] == []

    # Outra colecao do MongoDB permanece intacta
    user_seed = asyncio.run(mongo_db["users"].find_one({"_id": "admin-seed"}))
    assert user_seed == {"_id": "admin-seed", "email": "admin@hotel.com"}


def test_reexecucao_da_reconstrucao_e_idempotente(db_session, mongo_db):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel = HotelService(db_session).criar("Hotel Idempotente", cidade.id, 5)
    QuartoService(db_session).criar(
        hotel.id, "301", "Luxo", Decimal("500.00"), 2, 1
    )

    service = CatalogoProjecaoService(db_session, mongo_db)
    primeiro = asyncio.run(service.reconstruir_catalogo())
    docs_primeira = asyncio.run(CatalogoMongoRepository(mongo_db).list_all())

    segundo = asyncio.run(service.reconstruir_catalogo())
    docs_segunda = asyncio.run(CatalogoMongoRepository(mongo_db).list_all())

    assert primeiro.sincronizados == 1
    assert segundo.sincronizados == 1
    assert segundo.removidos == 0
    assert len(docs_segunda) == 1
    assert docs_segunda == docs_primeira


def test_sincronizar_hotel_inexistente_remove_da_projecao(db_session, mongo_db):
    hotel_removido_id = str(uuid.uuid4())
    asyncio.run(
        mongo_db[CATALOGO_HOTEIS_COLLECTION].replace_one(
            {"_id": hotel_removido_id},
            {"_id": hotel_removido_id, "nome": "Hotel Removido"},
            upsert=True,
        )
    )

    service = CatalogoProjecaoService(db_session, mongo_db)
    retorno = asyncio.run(service.sincronizar_hotel(uuid.UUID(hotel_removido_id)))

    assert retorno is None
    assert (
        asyncio.run(
            CatalogoMongoRepository(mongo_db).get_by_hotel_id(hotel_removido_id)
        )
        is None
    )


def test_falha_mongo_lanca_erro_explicito_no_service(db_session):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel = HotelService(db_session).criar("Hotel Erro Mongo", cidade.id, 4)

    service = CatalogoProjecaoService(db_session, _MongoIndisponivelDatabase())

    with pytest.raises(SincronizacaoCatalogoError):
        asyncio.run(service.sincronizar_hotel(hotel.id))

    with pytest.raises(SincronizacaoCatalogoError):
        asyncio.run(service.reconstruir_catalogo())


def test_falha_mongo_na_api_preserva_transacao_postgres_e_registra_log(
    client, db_session, admin_headers, caplog
):
    cidade = CidadeService(db_session).criar("Fortaleza")
    app.dependency_overrides[get_mongo_db] = lambda: _MongoIndisponivelDatabase()

    with caplog.at_level(logging.ERROR):
        response = client.post(
            "/api/v1/hoteis",
            json={
                "nome": "Hotel Resiliente",
                "cidade_id": str(cidade.id),
                "categoria_estrelas": 4,
            },
            headers=admin_headers,
        )

    assert response.status_code == 201
    hotel_id = response.json()["id"]

    # Transacao oficial no banco relacional foi preservada
    consulta = client.get("/api/v1/hoteis")
    assert consulta.status_code == 200
    assert any(h["id"] == hotel_id for h in consulta.json())

    # Falha nao passou despercebida: registrada em log de erro
    assert any(
        "catalogo_hoteis" in rec.message and hotel_id in rec.message
        for rec in caplog.records
    )


def test_recuperacao_por_reconstrucao_apos_falha_de_sincronizacao(
    client, db_session, mongo_db, admin_headers
):
    cidade = CidadeService(db_session).criar("Fortaleza")

    # Etapa 1: MongoDB falha durante criacao do hotel e do quarto
    app.dependency_overrides[get_mongo_db] = lambda: _MongoIndisponivelDatabase()

    resp_hotel = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Recuperado",
            "cidade_id": str(cidade.id),
            "categoria_estrelas": 5,
        },
        headers=admin_headers,
    )
    assert resp_hotel.status_code == 201
    hotel_id = resp_hotel.json()["id"]

    resp_quarto = client.post(
        "/api/v1/quartos",
        json={
            "hotel_id": hotel_id,
            "numero": "501",
            "tipo": "Presidencial",
            "preco_diaria": "900.00",
            "max_adultos": 4,
            "max_criancas": 2,
        },
        headers=admin_headers,
    )
    assert resp_quarto.status_code == 201

    # Projecao ainda vazia devido a indisponibilidade durante as escritas
    assert asyncio.run(CatalogoMongoRepository(mongo_db).list_all()) == []

    # Etapa 2: MongoDB volta e reconstrucao restaura a consistencia
    service = CatalogoProjecaoService(db_session, mongo_db)
    resultado = asyncio.run(service.reconstruir_catalogo())

    assert resultado.total_hoteis == 1
    assert resultado.sincronizados == 1
    doc = asyncio.run(
        CatalogoMongoRepository(mongo_db).get_by_hotel_id(hotel_id)
    )
    assert doc is not None
    assert doc["nome"] == "Hotel Recuperado"
    assert len(doc["quartos"]) == 1
    assert doc["quartos"][0]["numero"] == "501"
    assert doc["quartos"][0]["preco_diaria"] == 900.0


def test_associacao_de_comodidade_via_api_atualiza_catalogo_hoteis(
    client, db_session, mongo_db, admin_headers
):
    cidade = CidadeService(db_session).criar("Fortaleza")
    resp_hotel = client.post(
        "/api/v1/hoteis",
        json={
            "nome": "Hotel Comodidades Sync",
            "cidade_id": str(cidade.id),
            "categoria_estrelas": 5,
        },
        headers=admin_headers,
    )
    assert resp_hotel.status_code == 201
    hotel_id = resp_hotel.json()["id"]

    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    piscina = ComodidadeService(db_session).criar("Piscina")

    resp_wifi = client.post(
        f"/api/v1/hoteis/{hotel_id}/comodidades",
        json={"comodidade_id": str(wifi.id)},
        headers=admin_headers,
    )
    resp_piscina = client.post(
        f"/api/v1/hoteis/{hotel_id}/comodidades",
        json={"comodidade_id": str(piscina.id)},
        headers=admin_headers,
    )

    assert resp_wifi.status_code == 201
    assert resp_piscina.status_code == 201

    docs = asyncio.run(CatalogoMongoRepository(mongo_db).list_all())
    assert len(docs) == 1
    assert docs[0]["_id"] == hotel_id
    assert docs[0]["comodidades"] == ["Piscina", "Wi-Fi"]


def test_desassociacao_de_comodidade_via_api_atualiza_catalogo_hoteis(
    client, db_session, mongo_db, admin_headers
):
    cidade = CidadeService(db_session).criar("Aquiraz")
    hotel = HotelService(db_session).criar("Resort Sync", cidade.id, 5)
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    piscina = ComodidadeService(db_session).criar("Piscina")

    assert (
        client.post(
            f"/api/v1/hoteis/{hotel.id}/comodidades",
            json={"comodidade_id": str(wifi.id)},
            headers=admin_headers,
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/hoteis/{hotel.id}/comodidades",
            json={"comodidade_id": str(piscina.id)},
            headers=admin_headers,
        ).status_code
        == 201
    )

    resp_delete = client.delete(
        f"/api/v1/hoteis/{hotel.id}/comodidades/{wifi.id}",
        headers=admin_headers,
    )
    assert resp_delete.status_code == 204

    doc = asyncio.run(
        CatalogoMongoRepository(mongo_db).get_by_hotel_id(str(hotel.id))
    )
    assert doc is not None
    assert doc["comodidades"] == ["Piscina"]


def test_falha_mongo_ao_associar_ou_desvincular_comodidade_preserva_postgres(
    client, db_session, admin_headers, caplog
):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel = HotelService(db_session).criar("Hotel Resiliente Comod", cidade.id)
    wifi = ComodidadeService(db_session).criar("Wi-Fi")

    app.dependency_overrides[get_mongo_db] = lambda: _MongoIndisponivelDatabase()

    with caplog.at_level(logging.ERROR):
        resp_post = client.post(
            f"/api/v1/hoteis/{hotel.id}/comodidades",
            json={"comodidade_id": str(wifi.id)},
            headers=admin_headers,
        )
        assert resp_post.status_code == 201

        vinculos_pos_post = client.get(
            f"/api/v1/hoteis/{hotel.id}/comodidades"
        )
        assert [c["id"] for c in vinculos_pos_post.json()] == [str(wifi.id)]

        resp_del = client.delete(
            f"/api/v1/hoteis/{hotel.id}/comodidades/{wifi.id}",
            headers=admin_headers,
        )
        assert resp_del.status_code == 204

        vinculos_pos_del = client.get(f"/api/v1/hoteis/{hotel.id}/comodidades")
        assert vinculos_pos_del.json() == []

    erros_sync = [
        rec
        for rec in caplog.records
        if "catalogo_hoteis" in rec.message and str(hotel.id) in rec.message
    ]
    assert len(erros_sync) >= 2


def test_inicializacao_cria_indices_uma_vez_sem_recriar_por_requisicao(
    client, db_session, mongo_db, admin_headers
):
    colecao = mongo_db[CATALOGO_HOTEIS_COLLECTION]
    assert colecao.create_index_calls == 6
    assert set(colecao.indexes) == {
        "cidade.cidade_id",
        "cidade.nome",
        "categoria_estrelas",
        "quartos.max_adultos",
        "quartos.max_criancas",
        "quartos.preco_diaria",
    }

    cidade = CidadeService(db_session).criar("Fortaleza")
    wifi = ComodidadeService(db_session).criar("Wi-Fi")

    resp_hotel = client.post(
        "/api/v1/hoteis",
        json={"nome": "Hotel Indices", "cidade_id": str(cidade.id)},
        headers=admin_headers,
    )
    assert resp_hotel.status_code == 201
    hotel_id = resp_hotel.json()["id"]

    assert (
        client.post(
            "/api/v1/quartos",
            json={
                "hotel_id": hotel_id,
                "numero": "101",
                "tipo": "Casal",
                "preco_diaria": "200.00",
                "max_adultos": 2,
                "max_criancas": 0,
            },
            headers=admin_headers,
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/hoteis/{hotel_id}/comodidades",
            json={"comodidade_id": str(wifi.id)},
            headers=admin_headers,
        ).status_code
        == 201
    )

    # Indices nao foram recriados em nenhuma requisicao HTTP de escrita
    assert colecao.create_index_calls == 6


def test_inicializar_indices_catalogo_trata_falha_de_forma_controlada(caplog):
    with caplog.at_level(logging.ERROR):
        sucesso = asyncio.run(
            inicializar_indices_catalogo(_MongoIndisponivelDatabase())
        )

    assert sucesso is False
    assert any(
        "Falha ao inicializar indices da colecao catalogo_hoteis"
        in rec.message
        for rec in caplog.records
    )


def test_falha_na_consulta_sql_da_sincronizacao_e_tratada_sem_reverter_api(
    client, db_session, mongo_db, admin_headers, monkeypatch, caplog
):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel_existente = HotelService(db_session).criar(
        nome="Hotel Consulta Falha",
        cidade_id=cidade.id,
        categoria_estrelas=4,
    )

    def _falhar_consulta_detalhes(self, hotel_id):
        raise RuntimeError("Falha simulada na consulta SQL da projecao")

    monkeypatch.setattr(
        HotelRepository,
        "get_by_id_com_detalhes",
        _falhar_consulta_detalhes,
    )

    service = CatalogoProjecaoService(db_session, mongo_db)

    # 1. sincronizar_hotel() converte RuntimeError em SincronizacaoCatalogoError
    with pytest.raises(SincronizacaoCatalogoError):
        asyncio.run(service.sincronizar_hotel(hotel_existente.id))

    # 2. sincronizar_hotel_seguro() retorna sucesso=False sem propagar excecao
    resultado = asyncio.run(service.sincronizar_hotel_seguro(hotel_existente.id))
    assert resultado.sucesso is False
    assert resultado.hotel_id == str(hotel_existente.id)
    assert resultado.erro is not None

    # 3, 4 e 5. POST /api/v1/hoteis retorna 201, persiste no SQL e registra log
    caplog.clear()
    with caplog.at_level(logging.ERROR):
        response = client.post(
            "/api/v1/hoteis",
            json={
                "nome": "Hotel Persistido Apos Falha SQL Sync",
                "cidade_id": str(cidade.id),
                "categoria_estrelas": 5,
            },
            headers=admin_headers,
        )

    assert response.status_code == 201
    hotel_criado_id = response.json()["id"]

    consulta = client.get("/api/v1/hoteis")
    assert consulta.status_code == 200
    assert any(h["id"] == hotel_criado_id for h in consulta.json())

    assert any(
        "catalogo_hoteis" in rec.message and hotel_criado_id in rec.message
        for rec in caplog.records
    )
