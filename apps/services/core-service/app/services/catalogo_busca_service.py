from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.catalogo_mongo_repository import CatalogoMongoRepository


class CatalogoBuscaService:
    """Organiza os resultados da busca publica de hoteis."""

    def __init__(self, mongo_db: AsyncIOMotorDatabase):
        self.catalogo = CatalogoMongoRepository(mongo_db)

    async def buscar_hoteis(
        self,
        cidade_id: str | None = None,
        estrelas: int | None = None,
        adultos: int | None = None,
        criancas: int | None = None,
    ) -> list[dict]:
        documentos = await self.catalogo.buscar_hoteis(
            cidade_id=cidade_id,
            estrelas=estrelas,
            adultos=adultos,
            criancas=criancas,
        )

        if adultos is None and criancas is None:
            return documentos

        resultados = []

        for documento in documentos:
            quartos_compativeis = [
                quarto
                for quarto in documento.get("quartos", [])
                if (
                    adultos is None
                    or quarto["max_adultos"] >= adultos
                )
                and (
                    criancas is None
                    or quarto["max_criancas"] >= criancas
                )
            ]

            if quartos_compativeis:
                resultados.append(
                    {
                        **documento,
                        "quartos": quartos_compativeis,
                    }
                )

        return resultados