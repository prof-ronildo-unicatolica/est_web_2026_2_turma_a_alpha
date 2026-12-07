from decimal import Decimal
from uuid import uuid4

import pytest

from app.services.hotel_service import CidadeService, HotelService
from app.services.quarto_service import (
    DadosQuartoInvalidosError,
    HotelNaoEncontradoError,
    QuartoNaoEncontradoError,
    QuartoService,
)


def criar_hotel(db_session):
    cidade = CidadeService(db_session).criar("Fortaleza")

    return HotelService(db_session).criar(
        nome="Hotel Central",
        cidade_id=cidade.id,
    )


def test_criar_quarto_valido(db_session):
    hotel = criar_hotel(db_session)
    service = QuartoService(db_session)

    quarto = service.criar(
        hotel_id=hotel.id,
        numero="101",
        tipo="Casal",
        preco_diaria=Decimal("250.00"),
        max_adultos=2,
        max_criancas=1,
    )

    assert quarto.id is not None
    assert quarto.hotel_id == hotel.id
    assert quarto.numero == "101"
    assert quarto.tipo == "Casal"
    assert quarto.preco_diaria == Decimal("250.00")
    assert quarto.max_adultos == 2
    assert quarto.max_criancas == 1


def test_criar_quarto_normaliza_numero_e_tipo(db_session):
    hotel = criar_hotel(db_session)
    service = QuartoService(db_session)

    quarto = service.criar(
        hotel_id=hotel.id,
        numero="  101  ",
        tipo="  Casal  ",
        preco_diaria=Decimal("250.00"),
        max_adultos=2,
    )

    assert quarto.numero == "101"
    assert quarto.tipo == "Casal"


def test_criar_quarto_rejeita_hotel_inexistente(db_session):
    service = QuartoService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.criar(
            hotel_id=uuid4(),
            numero="101",
            tipo="Casal",
            preco_diaria=Decimal("250.00"),
            max_adultos=2,
        )


@pytest.mark.parametrize(
    ("numero", "tipo"),
    [
        ("", "Casal"),
        ("   ", "Casal"),
        ("101", ""),
        ("101", "   "),
    ],
)
def test_criar_quarto_rejeita_texto_vazio(
    db_session,
    numero,
    tipo,
):
    hotel = criar_hotel(db_session)
    service = QuartoService(db_session)

    with pytest.raises(DadosQuartoInvalidosError):
        service.criar(
            hotel_id=hotel.id,
            numero=numero,
            tipo=tipo,
            preco_diaria=Decimal("250.00"),
            max_adultos=2,
        )


@pytest.mark.parametrize(
    ("preco_diaria", "max_adultos", "max_criancas"),
    [
        (Decimal("-0.01"), 2, 0),
        (Decimal("100.00"), 0, 0),
        (Decimal("100.00"), 2, -1),
    ],
)
def test_criar_quarto_rejeita_valores_invalidos(
    db_session,
    preco_diaria,
    max_adultos,
    max_criancas,
):
    hotel = criar_hotel(db_session)
    service = QuartoService(db_session)

    with pytest.raises(DadosQuartoInvalidosError):
        service.criar(
            hotel_id=hotel.id,
            numero="101",
            tipo="Casal",
            preco_diaria=preco_diaria,
            max_adultos=max_adultos,
            max_criancas=max_criancas,
        )


def test_listar_quartos_por_hotel(db_session):
    cidade = CidadeService(db_session).criar("Fortaleza")
    hotel_a = HotelService(db_session).criar("Hotel A", cidade.id)
    hotel_b = HotelService(db_session).criar("Hotel B", cidade.id)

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

    quartos = service.listar(hotel_id=hotel_a.id)

    assert len(quartos) == 2
    assert {quarto.numero for quarto in quartos} == {"101", "102"}
    assert all(quarto.hotel_id == hotel_a.id for quarto in quartos)


def test_listar_quartos_rejeita_hotel_inexistente(db_session):
    service = QuartoService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        service.listar(hotel_id=uuid4())


def test_obter_quarto_inexistente(db_session):
    service = QuartoService(db_session)

    with pytest.raises(QuartoNaoEncontradoError):
        service.obter(uuid4())


def test_atualizar_quarto(db_session):
    hotel = criar_hotel(db_session)
    service = QuartoService(db_session)

    quarto = service.criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    atualizado = service.atualizar(
        quarto.id,
        {
            "numero": "  102  ",
            "tipo": "  Familia  ",
            "preco_diaria": Decimal("350.00"),
            "max_adultos": 3,
            "max_criancas": 2,
        },
    )

    assert atualizado.numero == "102"
    assert atualizado.tipo == "Familia"
    assert atualizado.preco_diaria == Decimal("350.00")
    assert atualizado.max_adultos == 3
    assert atualizado.max_criancas == 2


def test_atualizar_quarto_rejeita_valor_invalido(db_session):
    hotel = criar_hotel(db_session)
    service = QuartoService(db_session)

    quarto = service.criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    with pytest.raises(DadosQuartoInvalidosError):
        service.atualizar(
            quarto.id,
            {"preco_diaria": Decimal("-1.00")},
        )


def test_excluir_quarto(db_session):
    hotel = criar_hotel(db_session)
    service = QuartoService(db_session)

    quarto = service.criar(
        hotel.id,
        "101",
        "Casal",
        Decimal("200.00"),
        2,
    )

    quarto_id = quarto.id

    service.excluir(quarto_id)

    assert service.repository.get_by_id(quarto_id) is None
