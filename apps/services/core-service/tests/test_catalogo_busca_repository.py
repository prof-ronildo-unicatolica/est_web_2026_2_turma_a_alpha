import asyncio
from unittest.mock import AsyncMock, MagicMock

from app.repositories.catalogo_mongo_repository import CatalogoMongoRepository


def test_buscar_hoteis_combina_capacidades_no_mesmo_quarto():
    mongo_db = MagicMock()
    collection = mongo_db.__getitem__.return_value
    cursor = collection.find.return_value
    cursor.sort.return_value = cursor
    cursor.to_list = AsyncMock(return_value=[])

    repository = CatalogoMongoRepository(mongo_db)

    resultado = asyncio.run(
        repository.buscar_hoteis(
            adultos=2,
            criancas=1,
        )
    )

    collection.find.assert_called_once_with(
        {
            "quartos": {
                "$elemMatch": {
                    "max_adultos": {"$gte": 2},
                    "max_criancas": {"$gte": 1},
                }
            }
        }
    )

    cursor.sort.assert_called_once_with("nome", 1)
    assert resultado == []

def test_buscar_hoteis_filtra_cidade_e_estrelas():
    mongo_db = MagicMock()
    collection = mongo_db.__getitem__.return_value
    cursor = collection.find.return_value
    cursor.sort.return_value = cursor
    cursor.to_list = AsyncMock(return_value=[])

    repository = CatalogoMongoRepository(mongo_db)

    cidade_id = "550e8400-e29b-41d4-a716-446655440000"

    resultado = asyncio.run(
        repository.buscar_hoteis(
            cidade_id=cidade_id,
            estrelas=4,
        )
    )

    collection.find.assert_called_once_with(
        {
            "cidade.cidade_id": cidade_id,
            "categoria_estrelas": 4,
        }
    )

    cursor.sort.assert_called_once_with("nome", 1)
    assert resultado == []