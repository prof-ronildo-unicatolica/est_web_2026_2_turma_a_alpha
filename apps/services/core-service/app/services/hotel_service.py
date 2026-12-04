from sqlalchemy.orm import Session

from app.models.hotel import Cidade, Hotel
from app.repositories.hotel_repository import CidadeRepository, HotelRepository

# --- Excecoes de dominio -----------------------------------------------------


class RegraDeNegocioError(Exception):
    """Base de todas as excecoes de negocio deste modulo."""


class CidadeJaExisteError(RegraDeNegocioError):
    pass


class CidadeNaoEncontradaError(RegraDeNegocioError):
    pass


class NomeInvalidoError(RegraDeNegocioError):
    pass


# --- Helpers -----------------------------------------------------------------


def _normalizar_nome(nome: str, rotulo: str) -> str:
    """Remove espacos nas pontas e impede nome vazio."""
    nome = nome.strip()
    if not nome:
        raise NomeInvalidoError(f"O nome {rotulo} nao pode ser vazio.")
    return nome


# --- Services ----------------------------------------------------------------


class CidadeService:
    def __init__(self, db: Session):
        self.repository = CidadeRepository(db)

    def criar(
        self,
        nome: str,
        limite_territorial: dict | None = None,
    ) -> Cidade:
        nome = _normalizar_nome(nome, "da cidade")

        if self.repository.get_by_nome(nome):
            raise CidadeJaExisteError(
                f"Ja existe uma cidade chamada '{nome}'."
            )

        return self.repository.create(
            nome=nome,
            limite_territorial=limite_territorial,
        )

    def listar(self) -> list[Cidade]:
        return self.repository.list()


class HotelService:
    def __init__(self, db: Session):
        self.repository = HotelRepository(db)
        self.cidades = CidadeRepository(db)

    def _exigir_cidade(self, cidade_id) -> None:
        if not self.cidades.get_by_id(cidade_id):
            raise CidadeNaoEncontradaError(
                f"Nao existe cidade com id '{cidade_id}'."
            )

    def criar(
        self,
        nome: str,
        cidade_id,
        categoria_estrelas: int | None = None,
    ) -> Hotel:
        nome = _normalizar_nome(nome, "do hotel")
        self._exigir_cidade(cidade_id)

        return self.repository.create(
            nome=nome,
            cidade_id=cidade_id,
            categoria_estrelas=categoria_estrelas,
        )

    def listar(self, cidade_id=None) -> list[Hotel]:
        if cidade_id is None:
            return self.repository.list()

        self._exigir_cidade(cidade_id)
        return self.repository.list_by_cidade(cidade_id)
