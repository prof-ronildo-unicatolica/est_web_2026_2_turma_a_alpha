import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.tarifa_temporada import TarifaTemporada
from app.services.hotel_service import CidadeService, HotelService


def criar_hotel(db_session):
    cidade = CidadeService(db_session).criar("Fortaleza")
    return HotelService(db_session).criar(
        nome="Hotel Central",
        cidade_id=cidade.id,
    )


def criar_tarifa(hotel_id, **alteracoes):
    dados = {
        "hotel_id": hotel_id,
        "nome": "Alta Temporada",
        "data_inicio": date(2027, 1, 1),
        "data_fim": date(2027, 1, 31),
        "multiplicador": Decimal("1.50"),
    }
    dados.update(alteracoes)
    return TarifaTemporada(**dados)


def test_criar_e_consultar_tarifa_temporada(db_session):
    hotel = criar_hotel(db_session)
    tarifa = criar_tarifa(hotel.id)

    db_session.add(tarifa)
    db_session.commit()

    hotel_id = hotel.id
    tarifa_id = tarifa.id

    db_session.expunge_all()

    encontrada = db_session.get(TarifaTemporada, tarifa_id)

    assert encontrada is not None
    assert isinstance(encontrada.id, uuid.UUID)
    assert encontrada.hotel_id == hotel_id
    assert encontrada.nome == "Alta Temporada"
    assert encontrada.data_inicio == date(2027, 1, 1)
    assert encontrada.data_fim == date(2027, 1, 31)
    assert encontrada.multiplicador == Decimal("1.50")


def test_hotel_pode_possuir_multiplas_tarifas(db_session):
    hotel = criar_hotel(db_session)

    alta = criar_tarifa(hotel.id)
    baixa = criar_tarifa(
        hotel.id,
        nome="Baixa Temporada",
        data_inicio=date(2027, 2, 1),
        data_fim=date(2027, 2, 28),
        multiplicador=Decimal("0.80"),
    )

    db_session.add_all([alta, baixa])
    db_session.commit()
    db_session.refresh(hotel)

    assert len(hotel.tarifas_temporada) == 2


def test_valores_decimais_sao_preservados(db_session):
    hotel = criar_hotel(db_session)
    tarifa = criar_tarifa(
        hotel.id,
        multiplicador=Decimal("0.85"),
    )

    db_session.add(tarifa)
    db_session.commit()
    db_session.refresh(tarifa)

    assert tarifa.multiplicador == Decimal("0.85")


def test_periodo_invalido_e_rejeitado(db_session):
    hotel = criar_hotel(db_session)
    tarifa = criar_tarifa(
        hotel.id,
        data_inicio=date(2027, 2, 10),
        data_fim=date(2027, 2, 1),
    )

    db_session.add(tarifa)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


@pytest.mark.parametrize(
    "multiplicador",
    [Decimal("0.00"), Decimal("-0.50")],
)
def test_multiplicador_nao_positivo_e_rejeitado(
    db_session, multiplicador
):
    hotel = criar_hotel(db_session)
    tarifa = criar_tarifa(
        hotel.id,
        multiplicador=multiplicador,
    )

    db_session.add(tarifa)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


@pytest.mark.parametrize(
    "campo",
    [
        "hotel_id",
        "nome",
        "data_inicio",
        "data_fim",
        "multiplicador",
    ],
)
def test_campos_obrigatorios_sao_validados(db_session, campo):
    hotel = criar_hotel(db_session)
    tarifa = criar_tarifa(hotel.id)
    setattr(tarifa, campo, None)

    db_session.add(tarifa)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()
