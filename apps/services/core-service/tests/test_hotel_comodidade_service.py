import uuid

import pytest

from app.services.comodidade_service import ComodidadeService
from app.services.hotel_comodidade_service import (
    AssociacaoJaExisteError,
    AssociacaoNaoEncontradaError,
    ComodidadeNaoEncontradaError,
    HotelComodidadeService,
    HotelNaoEncontradoError,
)
from app.services.hotel_service import CidadeService, HotelService


def criar_hotel(db_session, nome_cidade="Fortaleza", nome_hotel="Hotel Central"):
    cidade = CidadeService(db_session).criar(nome_cidade)
    return HotelService(db_session).criar(nome=nome_hotel, cidade_id=cidade.id)


def test_associar_comodidade_ao_hotel(db_session):
    hotel = criar_hotel(db_session)
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    service = HotelComodidadeService(db_session)

    associada = service.associar(hotel.id, wifi.id)

    assert associada.id == wifi.id
    assert associada.nome == "Wi-Fi"

    comodidades = service.listar(hotel.id)
    assert [c.id for c in comodidades] == [wifi.id]


def test_associar_multiplas_comodidades_no_mesmo_hotel_retorna_ordenado(
    db_session,
):
    hotel = criar_hotel(db_session)
    comodidade_service = ComodidadeService(db_session)
    wifi = comodidade_service.criar("Wi-Fi")
    ar = comodidade_service.criar("Ar-condicionado")
    piscina = comodidade_service.criar("Piscina")

    service = HotelComodidadeService(db_session)
    service.associar(hotel.id, wifi.id)
    service.associar(hotel.id, ar.id)
    service.associar(hotel.id, piscina.id)

    comodidades = service.listar(hotel.id)
    assert [c.nome for c in comodidades] == [
        "Ar-condicionado",
        "Piscina",
        "Wi-Fi",
    ]


def test_mesma_comodidade_em_hoteis_diferentes(db_session):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel_service = HotelService(db_session)
    hotel_a = hotel_service.criar("Hotel A", cidade.id)
    hotel_b = hotel_service.criar("Hotel B", cidade.id)

    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    service = HotelComodidadeService(db_session)

    service.associar(hotel_a.id, wifi.id)
    service.associar(hotel_b.id, wifi.id)

    assert [c.id for c in service.listar(hotel_a.id)] == [wifi.id]
    assert [c.id for c in service.listar(hotel_b.id)] == [wifi.id]


def test_associar_duplicada_rejeita_com_erro(db_session):
    hotel = criar_hotel(db_session)
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    service = HotelComodidadeService(db_session)

    service.associar(hotel.id, wifi.id)

    with pytest.raises(AssociacaoJaExisteError):
        service.associar(hotel.id, wifi.id)

    assert len(service.listar(hotel.id)) == 1


def test_associar_rejeita_hotel_inexistente(db_session):
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    service = HotelComodidadeService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.associar(uuid.uuid4(), wifi.id)


def test_associar_rejeita_comodidade_inexistente(db_session):
    hotel = criar_hotel(db_session)
    service = HotelComodidadeService(db_session)

    with pytest.raises(ComodidadeNaoEncontradaError):
        service.associar(hotel.id, uuid.uuid4())


def test_listar_rejeita_hotel_inexistente(db_session):
    service = HotelComodidadeService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.listar(uuid.uuid4())


def test_listar_hotel_sem_comodidades_retorna_lista_vazia(db_session):
    hotel = criar_hotel(db_session)
    service = HotelComodidadeService(db_session)

    assert service.listar(hotel.id) == []


def test_desassociar_remove_vinculo_sem_excluir_hotel_ou_comodidade(
    db_session,
):
    hotel = criar_hotel(db_session)
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    service = HotelComodidadeService(db_session)

    service.associar(hotel.id, wifi.id)
    service.desassociar(hotel.id, wifi.id)

    assert service.listar(hotel.id) == []
    assert service.hoteis.get_by_id(hotel.id) is not None
    assert service.comodidades.get_by_id(wifi.id) is not None


def test_desassociar_rejeita_associacao_inexistente(db_session):
    hotel = criar_hotel(db_session)
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    service = HotelComodidadeService(db_session)

    with pytest.raises(AssociacaoNaoEncontradaError):
        service.desassociar(hotel.id, wifi.id)


def test_desassociar_rejeita_hotel_inexistente(db_session):
    wifi = ComodidadeService(db_session).criar("Wi-Fi")
    service = HotelComodidadeService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.desassociar(uuid.uuid4(), wifi.id)


def test_desassociar_rejeita_comodidade_inexistente(db_session):
    hotel = criar_hotel(db_session)
    service = HotelComodidadeService(db_session)

    with pytest.raises(ComodidadeNaoEncontradaError):
        service.desassociar(hotel.id, uuid.uuid4())
