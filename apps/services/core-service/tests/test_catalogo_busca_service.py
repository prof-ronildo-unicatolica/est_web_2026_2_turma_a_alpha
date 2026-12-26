import asyncio
from unittest.mock import AsyncMock, MagicMock

from app.services.catalogo_busca_service import CatalogoBuscaService


def test_busca_retorna_apenas_quartos_compativeis():
    documentos = [
        {
            "_id": "hotel-1",
            "nome": "Hotel Central",
            "quartos": [
                {
                    "numero": "101",
                    "max_adultos": 2,
                    "max_criancas": 0,
                },
                {
                    "numero": "102",
                    "max_adultos": 4,
                    "max_criancas": 2,
                },
            ],
        },
        {
            "_id": "hotel-2",
            "nome": "Hotel Simples",
            "quartos": [
                {
                    "numero": "201",
                    "max_adultos": 2,
                    "max_criancas": 0,
                },
            ],
        },
    ]

    service = CatalogoBuscaService(MagicMock())

    service.catalogo.buscar_hoteis = AsyncMock(
        return_value=documentos
    )

    resultado = asyncio.run(
        service.buscar_hoteis(
            adultos=2,
            criancas=1,
        )
    )

    assert len(resultado) == 1
    assert resultado[0]["nome"] == "Hotel Central"
    assert len(resultado[0]["quartos"]) == 1
    assert resultado[0]["quartos"][0]["numero"] == "102"

    # A consulta nao deve modificar os documentos originais.
    assert len(documentos[0]["quartos"]) == 2

    service.catalogo.buscar_hoteis.assert_awaited_once_with(
        cidade_id=None,
        estrelas=None,
        adultos=2,
        criancas=1,
    )

def test_busca_sem_filtros_preserva_todos_os_quartos():
    documentos = [
        {
            "_id": "hotel-1",
            "nome": "Hotel Central",
            "quartos": [
                {"numero": "101", "max_adultos": 2, "max_criancas": 0},
                {"numero": "102", "max_adultos": 4, "max_criancas": 2},
            ],
        },
        {
            "_id": "hotel-2",
            "nome": "Hotel Simples",
            "quartos": [],
        },
    ]

    service = CatalogoBuscaService(MagicMock())
    service.catalogo.buscar_hoteis = AsyncMock(
        return_value=documentos
    )

    resultado = asyncio.run(service.buscar_hoteis())

    assert resultado == documentos
    assert len(resultado) == 2
    assert len(resultado[0]["quartos"]) == 2
    assert resultado[1]["quartos"] == []

    service.catalogo.buscar_hoteis.assert_awaited_once_with(
        cidade_id=None,
        estrelas=None,
        adultos=None,
        criancas=None,
    )