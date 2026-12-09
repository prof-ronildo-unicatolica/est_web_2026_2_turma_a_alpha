from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.quarto import Quarto
from app.repositories.hotel_repository import HotelRepository
from app.repositories.quarto_repository import QuartoRepository


class RegraDeNegocioQuartoError(Exception):
    """Base das excecoes de negocio relacionadas a quartos."""


class HotelNaoEncontradoError(RegraDeNegocioQuartoError):
    pass


class QuartoNaoEncontradoError(RegraDeNegocioQuartoError):
    pass


class DadosQuartoInvalidosError(RegraDeNegocioQuartoError):
    pass


def _normalizar_texto(valor: str, rotulo: str) -> str:
    valor = valor.strip()
    if not valor:
        raise DadosQuartoInvalidosError(
            f"O campo {rotulo} nao pode ser vazio."
        )
    return valor


class QuartoService:
    def __init__(self, db: Session):
        self.repository = QuartoRepository(db)
        self.hoteis = HotelRepository(db)

    def _exigir_hotel(self, hotel_id) -> None:
        if not self.hoteis.get_by_id(hotel_id):
            raise HotelNaoEncontradoError(
                f"Nao existe hotel com id '{hotel_id}'."
            )

    def _exigir_quarto(self, quarto_id) -> Quarto:
        quarto = self.repository.get_by_id(quarto_id)
        if quarto is None:
            raise QuartoNaoEncontradoError(
                f"Nao existe quarto com id '{quarto_id}'."
            )
        return quarto

    def criar(
        self,
        hotel_id,
        numero: str,
        tipo: str,
        preco_diaria: Decimal,
        max_adultos: int,
        max_criancas: int = 0,
    ) -> Quarto:
        self._exigir_hotel(hotel_id)

        numero = _normalizar_texto(numero, "numero")
        tipo = _normalizar_texto(tipo, "tipo")

        self._validar_valores(
            preco_diaria=preco_diaria,
            max_adultos=max_adultos,
            max_criancas=max_criancas,
        )

        return self.repository.create(
            hotel_id=hotel_id,
            numero=numero,
            tipo=tipo,
            preco_diaria=preco_diaria,
            max_adultos=max_adultos,
            max_criancas=max_criancas,
        )

    def listar(self, hotel_id=None) -> list[Quarto]:
        if hotel_id is None:
            return self.repository.list()

        self._exigir_hotel(hotel_id)
        return self.repository.list_by_hotel(hotel_id)

    def obter(self, quarto_id) -> Quarto:
        return self._exigir_quarto(quarto_id)

    def atualizar(self, quarto_id, dados: dict) -> Quarto:
        quarto = self._exigir_quarto(quarto_id)

        for campo, valor in dados.items():
            if valor is None:
                raise DadosQuartoInvalidosError(
                    f"O campo {campo} nao pode ser nulo."
                )

        if "numero" in dados:
            dados["numero"] = _normalizar_texto(
                dados["numero"],
                "numero",
            )

        if "tipo" in dados:
            dados["tipo"] = _normalizar_texto(
                dados["tipo"],
                "tipo",
            )

        self._validar_valores(
            preco_diaria=dados.get("preco_diaria", quarto.preco_diaria),
            max_adultos=dados.get("max_adultos", quarto.max_adultos),
            max_criancas=dados.get("max_criancas", quarto.max_criancas),
        )

        return self.repository.update(quarto, dados)

    def excluir(self, quarto_id) -> None:
        quarto = self._exigir_quarto(quarto_id)
        self.repository.delete(quarto)

    @staticmethod
    def _validar_valores(
        preco_diaria: Decimal,
        max_adultos: int,
        max_criancas: int,
    ) -> None:
        if preco_diaria < 0:
            raise DadosQuartoInvalidosError(
                "O preco da diaria nao pode ser negativo."
            )

        if max_adultos < 1:
            raise DadosQuartoInvalidosError(
                "O quarto deve comportar pelo menos um adulto."
            )

        if max_criancas < 0:
            raise DadosQuartoInvalidosError(
                "A capacidade de criancas nao pode ser negativa."
            )
