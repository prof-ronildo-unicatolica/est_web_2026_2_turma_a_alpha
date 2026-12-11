import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.database import get_db, get_mongo_db
from app.schemas.comodidade import (
    ComodidadeResponseSchema,
    HotelComodidadeCreateSchema,
)
from app.services.catalogo_projecao_service import CatalogoProjecaoService
from app.services.hotel_comodidade_service import (
    AssociacaoJaExisteError,
    AssociacaoNaoEncontradaError,
    ComodidadeNaoEncontradaError,
    HotelComodidadeService,
    HotelNaoEncontradoError,
)

router = APIRouter(prefix="/hoteis", tags=["Hoteis"])


@router.post(
    "/{hotel_id}/comodidades",
    response_model=ComodidadeResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Associa uma comodidade a um hotel",
    dependencies=[Depends(get_current_admin)],
)
async def associar_comodidade_ao_hotel(
    hotel_id: uuid.UUID,
    payload: HotelComodidadeCreateSchema,
    db: Annotated[Session, Depends(get_db)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_mongo_db)],
):
    service = HotelComodidadeService(db)
    try:
        comodidade = service.associar(
            hotel_id=hotel_id,
            comodidade_id=payload.comodidade_id,
        )
    except (HotelNaoEncontradoError, ComodidadeNaoEncontradaError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except AssociacaoJaExisteError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        ) from e

    await CatalogoProjecaoService(db, mongo_db).sincronizar_hotel_seguro(
        hotel_id
    )
    return comodidade


@router.get(
    "/{hotel_id}/comodidades",
    response_model=list[ComodidadeResponseSchema],
    summary="Lista as comodidades associadas a um hotel",
)
def listar_comodidades_do_hotel(
    hotel_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        return HotelComodidadeService(db).listar(hotel_id=hotel_id)
    except HotelNaoEncontradoError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.delete(
    "/{hotel_id}/comodidades/{comodidade_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a associacao entre um hotel e uma comodidade",
    dependencies=[Depends(get_current_admin)],
)
async def desassociar_comodidade_do_hotel(
    hotel_id: uuid.UUID,
    comodidade_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_mongo_db)],
):
    try:
        HotelComodidadeService(db).desassociar(
            hotel_id=hotel_id,
            comodidade_id=comodidade_id,
        )
    except (
        HotelNaoEncontradoError,
        ComodidadeNaoEncontradaError,
        AssociacaoNaoEncontradaError,
    ) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e

    await CatalogoProjecaoService(db, mongo_db).sincronizar_hotel_seguro(
        hotel_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
