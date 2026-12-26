import asyncio
import uuid

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.catalogo_busca_service import CatalogoBuscaService


def test_busca_real_combina_filtros_e_capacidades():
    async def executar():
        cliente = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000,
        )

        nome_banco = f"teste_catalogo_busca_{uuid.uuid4().hex}"
        banco = cliente[nome_banco]

        try:
            await banco["catalogo_hoteis"].insert_many(
                [
                    {
                        "_id": "hotel-incompativel",
                        "nome": "Hotel Incompativel",
                        "cidade": {"cidade_id": "cidade-1"},
                        "categoria_estrelas": 4,
                        "quartos": [
                            {
                                "numero": "101",
                                "max_adultos": 2,
                                "max_criancas": 0,
                            },
                            {
                                "numero": "102",
                                "max_adultos": 1,
                                "max_criancas": 2,
                            },
                        ],
                    },
                    {
                        "_id": "hotel-compativel",
                        "nome": "Hotel Compativel",
                        "cidade": {"cidade_id": "cidade-1"},
                        "categoria_estrelas": 4,
                        "quartos": [
                            {
                                "numero": "201",
                                "max_adultos": 2,
                                "max_criancas": 0,
                            },
                            {
                                "numero": "202",
                                "max_adultos": 3,
                                "max_criancas": 2,
                            },
                        ],
                    },
                    {
                        "_id": "hotel-outra-cidade",
                        "nome": "Hotel Outra Cidade",
                        "cidade": {"cidade_id": "cidade-2"},
                        "categoria_estrelas": 4,
                        "quartos": [
                            {
                                "numero": "301",
                                "max_adultos": 4,
                                "max_criancas": 3,
                            },
                        ],
                    },
                ]
            )

            resultado = await CatalogoBuscaService(
                banco
            ).buscar_hoteis(
                cidade_id="cidade-1",
                estrelas=4,
                adultos=2,
                criancas=2,
            )

            assert len(resultado) == 1
            assert resultado[0]["_id"] == "hotel-compativel"
            assert len(resultado[0]["quartos"]) == 1
            assert resultado[0]["quartos"][0]["numero"] == "202"

        finally:
            await cliente.drop_database(nome_banco)
            cliente.close()

    asyncio.run(executar())