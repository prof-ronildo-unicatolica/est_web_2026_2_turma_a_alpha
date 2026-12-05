import pytest
from sqlalchemy.exc import IntegrityError

from app.models.comodidade import Comodidade
from app.models.hotel import Cidade, Hotel, hotel_comodidades


def test_hotel_pode_ter_varias_comodidades(db_session):
    cidade = Cidade(nome="Cidade Comodidades Teste")

    hotel = Hotel(
        nome="Hotel Teste",
        cidade=cidade,
    )

    wifi = Comodidade(nome="Wi-Fi")
    piscina = Comodidade(nome="Piscina")

    hotel.comodidades.extend([wifi, piscina])

    db_session.add(hotel)
    db_session.commit()

    db_session.refresh(hotel)

    assert len(hotel.comodidades) == 2

    nomes = {comodidade.nome for comodidade in hotel.comodidades}

    assert nomes == {"Wi-Fi", "Piscina"}


def test_comodidade_pode_pertencer_a_varios_hoteis(db_session):
    cidade = Cidade(nome="Cidade Compartilhada")

    hotel_a = Hotel(nome="Hotel A", cidade=cidade)
    hotel_b = Hotel(nome="Hotel B", cidade=cidade)

    wifi = Comodidade(nome="Wi-Fi Compartilhado")

    wifi.hoteis.extend([hotel_a, hotel_b])

    db_session.add(wifi)
    db_session.commit()

    db_session.expire_all()

    comodidade = db_session.get(Comodidade, wifi.id)

    assert comodidade is not None
    assert len(comodidade.hoteis) == 2

    nomes_hoteis = {hotel.nome for hotel in comodidade.hoteis}

    assert nomes_hoteis == {"Hotel A", "Hotel B"}


def test_nao_permite_associacao_duplicada(db_session):
    cidade = Cidade(nome="Cidade Sem Duplicidade")
    hotel = Hotel(nome="Hotel Sem Duplicidade", cidade=cidade)
    wifi = Comodidade(nome="Wi-Fi Teste")

    hotel.comodidades.append(wifi)

    db_session.add(hotel)
    db_session.commit()

    with pytest.raises(IntegrityError):
        db_session.execute(
            hotel_comodidades.insert().values(
                hotel_id=hotel.id,
                comodidade_id=wifi.id,
            )
        )
        db_session.commit()

    db_session.rollback()