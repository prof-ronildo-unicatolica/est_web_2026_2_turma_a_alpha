from __future__ import annotations

import logging
from dataclasses import dataclass
from decimal import Decimal

from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.orm import Session

from app.models.hotel import Hotel
from app.repositories.catalogo_mongo_repository import CatalogoMongoRepository
from app.repositories.hotel_repository import HotelRepository

logger = logging.getLogger(__name__)


class SincronizacaoCatalogoError(Exception):
    """Erro ao sincronizar ou reconstruir a projecao `catalogo_hoteis`."""


@dataclass(frozen=True)
class ResultadoSincronizacaoHotel:
    hotel_id: str
    sucesso: bool
    erro: str | None = None


@dataclass(frozen=True)
class ResultadoReconstrucaoCatalogo:
    total_hoteis: int
    sincronizados: int
    removidos: int


def _normalizar_preco(valor: Decimal | float | int | str) -> float:
    """Converte preco_diaria (Decimal no Postgres) para numero decimal de leitura."""
    return float(Decimal(str(valor)).quantize(Decimal("0.01")))


def montar_documento_catalogo(hotel: Hotel) -> dict:
    """Monta o documento desnormalizado de um Hotel para a colecao `catalogo_hoteis`.

    Contrato para leitura otimizada (Issue #67 / futura Issue #68):
    - `_id` e `hotel_id`: UUID do hotel em string canonica (evita duplicidade).
    - `nome`: nome do hotel.
    - `categoria_estrelas`: inteiro (1..5) ou None.
    - `cidade`: `{"cidade_id": str, "nome": str}`.
    - `quartos`: lista ordenada por `(numero, quarto_id)`, cada item contendo
      `quarto_id`, `numero`, `tipo`, `preco_diaria` (float com 2 casas apenas
      para filtros/ordenacao de catalogo; calculos financeiros devem usar
      `Decimal` do PostgreSQL), `max_adultos` (int) e `max_criancas` (int).
    - `comodidades`: lista ordenada de nomes das comodidades vinculadas.
    """
    quartos_ordenados = sorted(
        hotel.quartos,
        key=lambda quarto: (quarto.numero, str(quarto.id)),
    )
    comodidades_ordenadas = sorted(
        comodidade.nome for comodidade in hotel.comodidades
    )

    hotel_id_str = str(hotel.id)

    return {
        "_id": hotel_id_str,
        "hotel_id": hotel_id_str,
        "nome": hotel.nome,
        "categoria_estrelas": hotel.categoria_estrelas,
        "cidade": {
            "cidade_id": str(hotel.cidade.id),
            "nome": hotel.cidade.nome,
        },
        "quartos": [
            {
                "quarto_id": str(quarto.id),
                "numero": quarto.numero,
                "tipo": quarto.tipo,
                "preco_diaria": _normalizar_preco(quarto.preco_diaria),
                "max_adultos": int(quarto.max_adultos),
                "max_criancas": int(quarto.max_criancas),
            }
            for quarto in quartos_ordenados
        ],
        "comodidades": comodidades_ordenadas,
    }


class CatalogoProjecaoService:
    """Mantem a projecao CQRS `catalogo_hoteis` a partir da fonte oficial PostgreSQL.

    Nota de consistencia: a sincronizacao por escrita reescreve o documento do
    hotel via upsert sem lock distribuido (eventualidade de *lost update* sob
    escritas concorrentes no mesmo hotel), mitigada pela reconstrucao
    idempotente em `reconstruir_catalogo()`.
    """

    def __init__(self, db: Session, mongo_db: AsyncIOMotorDatabase):
        self.hoteis = HotelRepository(db)
        self.catalogo = CatalogoMongoRepository(mongo_db)

    async def sincronizar_hotel(self, hotel_id) -> dict | None:
        try:
            hotel = self.hoteis.get_by_id_com_detalhes(hotel_id)

            if hotel is None:
                await self.catalogo.delete_hotel(str(hotel_id))
                return None

            documento = montar_documento_catalogo(hotel)
            await self.catalogo.upsert_hotel(documento)
            return documento
        except Exception as exc:
            logger.exception(
                "Falha ao sincronizar hotel '%s' na projecao catalogo_hoteis.",
                hotel_id,
            )
            raise SincronizacaoCatalogoError(
                f"Falha ao sincronizar hotel '{hotel_id}' no MongoDB: {exc}"
            ) from exc

    async def sincronizar_hotel_seguro(
        self, hotel_id
    ) -> ResultadoSincronizacaoHotel:
        """Sincroniza sem comprometer transacoes ja persistidas no PostgreSQL.

        Falhas de comunicacao com o MongoDB sao registradas explicitamente em log
        e sinalizadas no retorno, podendo ser recuperadas posteriormente com
        `reconstruir_catalogo()`.
        """
        try:
            await self.sincronizar_hotel(hotel_id)
            return ResultadoSincronizacaoHotel(
                hotel_id=str(hotel_id),
                sucesso=True,
            )
        except SincronizacaoCatalogoError as exc:
            logger.error(
                "Projecao catalogo_hoteis defasada para hotel '%s'. "
                "Execute a reconstrucao controlada apos restabelecer o MongoDB. "
                "Erro: %s",
                hotel_id,
                exc,
            )
            return ResultadoSincronizacaoHotel(
                hotel_id=str(hotel_id),
                sucesso=False,
                erro=str(exc),
            )

    async def reconstruir_catalogo(self) -> ResultadoReconstrucaoCatalogo:
        """Reconstroi de forma idempotente toda a colecao `catalogo_hoteis`.

        Atualiza/insere cada hotel existente no PostgreSQL via upsert por `_id`
        e remove apenas documentos orfaos da propria colecao `catalogo_hoteis`,
        sem apagar outras colecoes do banco.
        """
        hoteis = self.hoteis.list_com_detalhes()
        valid_ids: list[str] = []

        try:
            await self.catalogo.ensure_indexes()

            for hotel in hoteis:
                documento = montar_documento_catalogo(hotel)
                await self.catalogo.upsert_hotel(documento)
                valid_ids.append(documento["_id"])

            removidos = await self.catalogo.delete_stale_hotels(valid_ids)
        except Exception as exc:
            logger.exception(
                "Falha ao reconstruir a projecao catalogo_hoteis no MongoDB."
            )
            raise SincronizacaoCatalogoError(
                f"Falha ao reconstruir catalogo_hoteis no MongoDB: {exc}"
            ) from exc

        return ResultadoReconstrucaoCatalogo(
            total_hoteis=len(hoteis),
            sincronizados=len(valid_ids),
            removidos=removidos,
        )


async def inicializar_indices_catalogo(
    mongo_db: AsyncIOMotorDatabase,
) -> bool:
    """Garante de forma idempotente os indices da colecao `catalogo_hoteis`.

    Deve ser chamada apenas na inicializacao controlada da aplicacao ou na
    reconstrucao do catalogo, evitando recriacao de indices a cada requisicao.
    """
    try:
        await CatalogoMongoRepository(mongo_db).ensure_indexes()
        return True
    except Exception as exc:
        logger.error(
            "Falha ao inicializar indices da colecao catalogo_hoteis no MongoDB: %s",
            exc,
        )
        return False
