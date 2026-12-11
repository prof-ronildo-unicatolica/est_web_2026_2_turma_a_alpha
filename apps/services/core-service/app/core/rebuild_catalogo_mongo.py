import asyncio
import logging

from app.core.database import SessionLocal, get_mongo_db
from app.services.catalogo_projecao_service import (
    CatalogoProjecaoService,
    ResultadoReconstrucaoCatalogo,
)

logger = logging.getLogger(__name__)


async def rebuild_catalogo_hoteis() -> ResultadoReconstrucaoCatalogo:
    """Executa a reconstrucao idempotente da projecao `catalogo_hoteis`."""
    db = SessionLocal()
    try:
        mongo_db = get_mongo_db()
        service = CatalogoProjecaoService(db=db, mongo_db=mongo_db)
        resultado = await service.reconstruir_catalogo()
        logger.info(
            "Reconstrucao de catalogo_hoteis concluida: "
            "total_hoteis=%d, sincronizados=%d, removidos=%d.",
            resultado.total_hoteis,
            resultado.sincronizados,
            resultado.removidos,
        )
        return resultado
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(rebuild_catalogo_hoteis())
