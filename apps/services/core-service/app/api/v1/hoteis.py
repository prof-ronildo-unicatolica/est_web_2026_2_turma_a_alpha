import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.schemas.hotel import HotelCreateSchema, HotelResponseSchema
from app.services.hotel_service import (
    CidadeNaoEncontradaError,
    HotelService,
    NomeInvalidoError,
)

router = APIRouter(prefix="/hoteis", tags=["Hoteis"])


@router.post(
    "",
    response_model=HotelResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Cria um hotel vinculado a uma cidade",
    dependencies=[Depends(get_current_admin)],
)
def criar_hotel(
    payload: HotelCreateSchema,
    db: Annotated[Session, Depends(get_db)],
):
    service = HotelService(db)
    try:
        return service.criar(
            nome=payload.nome,
            cidade_id=payload.cidade_id,
            categoria_estrelas=payload.categoria_estrelas,
        )
    except NomeInvalidoError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e
    except CidadeNaoEncontradaError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.get(
    "",
    response_model=list[HotelResponseSchema],
    summary="Lista os hoteis, com a cidade aninhada",
)
def listar_hoteis(
    db: Annotated[Session, Depends(get_db)],
    cidade_id: Annotated[
        uuid.UUID | None,
        Query(description="Filtra os hoteis de uma cidade especifica"),
    ] = None,
):
    try:
        return HotelService(db).listar(cidade_id=cidade_id)
    except CidadeNaoEncontradaError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
