from sqlalchemy.orm import Session

from app.models.comodidade import Comodidade
from app.models.hotel import Hotel
from app.repositories.comodidade_repository import ComodidadeRepository
from app.repositories.hotel_comodidade_repository import (
    HotelComodidadeRepository,
)
from app.repositories.hotel_repository import HotelRepository


class RegraDeNegocioHotelComodidadeError(Exception):
    """Base das excecoes de negocio para comodidades de hoteis."""


class HotelNaoEncontradoError(RegraDeNegocioHotelComodidadeError):
    pass


class ComodidadeNaoEncontradaError(RegraDeNegocioHotelComodidadeError):
    pass


class AssociacaoJaExisteError(RegraDeNegocioHotelComodidadeError):
    pass


class AssociacaoNaoEncontradaError(RegraDeNegocioHotelComodidadeError):
    pass


class HotelComodidadeService:
    def __init__(self, db: Session):
        self.hoteis = HotelRepository(db)
        self.comodidades = ComodidadeRepository(db)
        self.repository = HotelComodidadeRepository(db)

    def _exigir_hotel(self, hotel_id) -> Hotel:
        hotel = self.hoteis.get_by_id(hotel_id)
        if hotel is None:
            raise HotelNaoEncontradoError(
                f"Nao existe hotel com id '{hotel_id}'."
            )
        return hotel

    def _exigir_comodidade(self, comodidade_id) -> Comodidade:
        comodidade = self.comodidades.get_by_id(comodidade_id)
        if comodidade is None:
            raise ComodidadeNaoEncontradaError(
                f"Nao existe comodidade com id '{comodidade_id}'."
            )
        return comodidade

    def associar(self, hotel_id, comodidade_id) -> Comodidade:
        hotel = self._exigir_hotel(hotel_id)
        comodidade = self._exigir_comodidade(comodidade_id)

        if self.repository.exists(hotel.id, comodidade.id):
            raise AssociacaoJaExisteError(
                f"A comodidade '{comodidade.nome}' ja esta associada "
                f"ao hotel '{hotel.nome}'."
            )

        return self.repository.associate(hotel, comodidade)

    def listar(self, hotel_id) -> list[Comodidade]:
        self._exigir_hotel(hotel_id)
        return self.repository.list_by_hotel(hotel_id)

    def desassociar(self, hotel_id, comodidade_id) -> None:
        hotel = self._exigir_hotel(hotel_id)
        comodidade = self._exigir_comodidade(comodidade_id)

        if not self.repository.exists(hotel.id, comodidade.id):
            raise AssociacaoNaoEncontradaError(
                f"A comodidade '{comodidade.nome}' nao esta associada "
                f"ao hotel '{hotel.nome}'."
            )

        self.repository.disassociate(hotel, comodidade)
