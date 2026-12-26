import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import PyMongoError

from app.core.database import get_mongo_db
from app.schemas.catalogo_busca import HotelCatalogoSchema
from app.services.catalogo_busca_service import CatalogoBuscaService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/catalogo", tags=["Catalogo"])


@router.get(
    "/hoteis",
    response_model=list[HotelCatalogoSchema],
    summary="Busca hoteis no catalogo MongoDB",
)
async def buscar_hoteis(
    cidade_id: uuid.UUID | None = Query(default=None),
    estrelas: int | None = Query(default=None, ge=1, le=5),
    adultos: int | None = Query(default=None, ge=1),
    criancas: int | None = Query(default=None, ge=0),
    mongo_db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    service = CatalogoBuscaService(mongo_db)

    try:
        return await service.buscar_hoteis(
            cidade_id=str(cidade_id) if cidade_id else None,
            estrelas=estrelas,
            adultos=adultos,
            criancas=criancas,
        )
    except PyMongoError as exc:
        logger.exception("Falha ao consultar catalogo de hoteis")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Catalogo de hoteis temporariamente indisponivel.",
        ) from exc