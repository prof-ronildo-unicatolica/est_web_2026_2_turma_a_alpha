import pytest

from app.services.comodidade_service import (
    ComodidadeJaExisteError,
    ComodidadeService,
    NomeComodidadeInvalidoError,
)


def test_criar_comodidade_valida(db_session):
    service = ComodidadeService(db_session)

    comodidade = service.criar("Wi-Fi")

    assert comodidade.id is not None
    assert comodidade.nome == "Wi-Fi"

    db_session.expire_all()

    comodidade_salva = service.repository.get_by_nome("Wi-Fi")

    assert comodidade_salva is not None
    assert comodidade_salva.id == comodidade.id


def test_criar_comodidade_normaliza_nome(db_session):
    service = ComodidadeService(db_session)

    comodidade = service.criar("  Piscina  ")

    assert comodidade.nome == "Piscina"


@pytest.mark.parametrize("nome", ["", "   "])
def test_criar_comodidade_rejeita_nome_invalido(db_session, nome):
    service = ComodidadeService(db_session)

    with pytest.raises(NomeComodidadeInvalidoError):
        service.criar(nome)


def test_criar_comodidade_rejeita_duplicada(db_session):
    service = ComodidadeService(db_session)

    service.criar("Wi-Fi")

    with pytest.raises(ComodidadeJaExisteError):
        service.criar("Wi-Fi")


def test_criar_comodidade_rejeita_duplicada_apos_normalizacao(db_session):
    service = ComodidadeService(db_session)

    service.criar("Piscina")

    with pytest.raises(ComodidadeJaExisteError):
        service.criar("  Piscina  ")


def test_listar_comodidades(db_session):
    service = ComodidadeService(db_session)

    service.criar("Wi-Fi")
    service.criar("Ar-condicionado")
    service.criar("Piscina")

    comodidades = service.listar()

    assert [comodidade.nome for comodidade in comodidades] == [
        "Ar-condicionado",
        "Piscina",
        "Wi-Fi",
    ]


def test_listar_comodidades_vazio(db_session):
    service = ComodidadeService(db_session)

    assert service.listar() == []
