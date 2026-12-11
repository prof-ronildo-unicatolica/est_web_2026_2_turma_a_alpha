import uuid
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.servico_adicional import ServicoAdicional


def test_criar_e_consultar_servico_adicional(db_session):
    servico = ServicoAdicional(
        nome="Café da Manhã Premium",
        preco=Decimal("45.50"),
    )

    db_session.add(servico)
    db_session.commit()

    encontrado = db_session.get(ServicoAdicional, servico.id)

    assert encontrado is not None
    assert encontrado.nome == "Café da Manhã Premium"
    assert encontrado.preco == Decimal("45.50")
    assert isinstance(encontrado.id, uuid.UUID)


def test_precos_decimais_sao_preservados(db_session):
    servico = ServicoAdicional(
        nome="Translado",
        preco=Decimal("80.75"),
    )

    db_session.add(servico)
    db_session.commit()
    db_session.refresh(servico)

    assert servico.preco == Decimal("80.75")


def test_servicos_possuem_identificadores_distintos(db_session):
    primeiro = ServicoAdicional(
        nome="Translado",
        preco=Decimal("80.00"),
    )

    segundo = ServicoAdicional(
        nome="Decoração Especial",
        preco=Decimal("120.00"),
    )

    db_session.add_all([primeiro, segundo])
    db_session.commit()

    assert primeiro.id != segundo.id


def test_preco_negativo_e_rejeitado(db_session):
    servico = ServicoAdicional(
        nome="Serviço Inválido",
        preco=Decimal("-10.00"),
    )

    db_session.add(servico)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


@pytest.mark.parametrize(
    ("nome", "preco"),
    [
        (None, Decimal("45.00")),
        ("Serviço sem preço", None),
    ],
)
def test_campos_obrigatorios_sao_validados(
    db_session, nome, preco
):
    servico = ServicoAdicional(
        nome=nome,
        preco=preco,
    )

    db_session.add(servico)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()
