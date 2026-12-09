import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.schemas.quarto import (
    QuartoCreateSchema,
    QuartoResponseSchema,
    QuartoUpdateSchema,
)
from app.services.quarto_service import (
    DadosQuartoInvalidosError,
    HotelNaoEncontradoError,
    QuartoNaoEncontradoError,
    QuartoService,
)

router = APIRouter(prefix="/quartos", tags=["Quartos"])


@router.post(
    "",
    response_model=QuartoResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Cria um quarto",
    dependencies=[Depends(get_current_admin)],
)
def criar_quarto(
    payload: QuartoCreateSchema,
    db: Session = Depends(get_db),
):
    service = QuartoService(db)

    try:
        return service.criar(
            hotel_id=payload.hotel_id,
            numero=payload.numero,
            tipo=payload.tipo,
            preco_diaria=payload.preco_diaria,
            max_adultos=payload.max_adultos,
            max_criancas=payload.max_criancas,
        )
    except HotelNaoEncontradoError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except DadosQuartoInvalidosError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e


@router.get(
    "",
    response_model=list[QuartoResponseSchema],
    summary="Lista os quartos",
)
def listar_quartos(
    hotel_id: uuid.UUID | None = Query(
        default=None,
        description="Filtra os quartos de um hotel especifico",
    ),
    db: Session = Depends(get_db),
):
    try:
        return QuartoService(db).listar(hotel_id=hotel_id)
    except HotelNaoEncontradoError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.get(
    "/{quarto_id}",
    response_model=QuartoResponseSchema,
    summary="Consulta um quarto",
)
def obter_quarto(
    quarto_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    try:
        return QuartoService(db).obter(quarto_id)
    except QuartoNaoEncontradoError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.patch(
    "/{quarto_id}",
    response_model=QuartoResponseSchema,
    summary="Atualiza um quarto",
    dependencies=[Depends(get_current_admin)],
)
def atualizar_quarto(
    quarto_id: uuid.UUID,
    payload: QuartoUpdateSchema,
    db: Session = Depends(get_db),
):
    dados = payload.model_dump(exclude_unset=True)

    try:
        return QuartoService(db).atualizar(
            quarto_id=quarto_id,
            dados=dados,
        )
    except QuartoNaoEncontradoError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except DadosQuartoInvalidosError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e


@router.delete(
    "/{quarto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Exclui um quarto",
    dependencies=[Depends(get_current_admin)],
)
def excluir_quarto(
    quarto_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    try:
        QuartoService(db).excluir(quarto_id)
    except QuartoNaoEncontradoError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e

    return Response(status_code=status.HTTP_204_NO_CONTENT)
