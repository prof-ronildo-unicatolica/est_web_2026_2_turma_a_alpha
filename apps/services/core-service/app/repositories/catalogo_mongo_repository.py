from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorDatabase

CATALOGO_HOTEIS_COLLECTION = "catalogo_hoteis"


class CatalogoMongoRepository:
    """Acesso exclusivo a colecao desnormalizada `catalogo_hoteis` no MongoDB."""

    def __init__(self, mongo_db: AsyncIOMotorDatabase):
        self.collection = mongo_db[CATALOGO_HOTEIS_COLLECTION]

    async def ensure_indexes(self) -> None:
        await self.collection.create_index("cidade.cidade_id")
        await self.collection.create_index("cidade.nome")
        await self.collection.create_index("categoria_estrelas")
        await self.collection.create_index("quartos.max_adultos")
        await self.collection.create_index("quartos.max_criancas")
        await self.collection.create_index("quartos.preco_diaria")

    async def upsert_hotel(self, documento: dict) -> None:
        await self.collection.replace_one(
            {"_id": documento["_id"]},
            documento,
            upsert=True,
        )

    async def delete_hotel(self, hotel_id: str) -> int:
        resultado = await self.collection.delete_one({"_id": str(hotel_id)})
        return resultado.deleted_count

    async def delete_stale_hotels(self, valid_hotel_ids: list[str]) -> int:
        resultado = await self.collection.delete_many(
            {"_id": {"$nin": valid_hotel_ids}}
        )
        return resultado.deleted_count

    async def get_by_hotel_id(self, hotel_id: str) -> dict | None:
        return await self.collection.find_one({"_id": str(hotel_id)})

    async def list_all(self) -> list[dict]:
        cursor = self.collection.find({}).sort("nome", 1)
        return await cursor.to_list(length=None)

    async def buscar_hoteis(
        self,
        cidade_id: str | None = None,
        estrelas: int | None = None,
        adultos: int | None = None,
        criancas: int | None = None,
    ) -> list[dict]:
        filtros = {}

        if cidade_id is not None:
            filtros["cidade.cidade_id"] = cidade_id

        if estrelas is not None:
            filtros["categoria_estrelas"] = estrelas

        filtros_quarto = {}

        if adultos is not None:
            filtros_quarto["max_adultos"] = {"$gte": adultos}

        if criancas is not None:
            filtros_quarto["max_criancas"] = {"$gte": criancas}

        if filtros_quarto:
            filtros["quartos"] = {"$elemMatch": filtros_quarto}

        cursor = self.collection.find(filtros).sort("nome", 1)

        return await cursor.to_list(length=None)
