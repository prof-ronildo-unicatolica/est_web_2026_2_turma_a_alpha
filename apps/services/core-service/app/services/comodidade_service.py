from sqlalchemy.orm import Session

from app.models.comodidade import Comodidade
from app.repositories.comodidade_repository import ComodidadeRepository


class RegraDeNegocioComodidadeError(Exception):
    """Base das excecoes de negocio de Comodidades."""


class ComodidadeJaExisteError(RegraDeNegocioComodidadeError):
    pass


class NomeComodidadeInvalidoError(RegraDeNegocioComodidadeError):
    pass


class ComodidadeService:
    def __init__(self, db: Session):
        self.repository = ComodidadeRepository(db)

    def criar(self, nome: str) -> Comodidade:
        nome = nome.strip()

        if not nome:
            raise NomeComodidadeInvalidoError(
                "O nome da comodidade nao pode ser vazio."
            )

        if self.repository.get_by_nome(nome):
            raise ComodidadeJaExisteError(
                f"Ja existe uma comodidade chamada '{nome}'."
            )

        return self.repository.create(nome)

    def listar(self) -> list[Comodidade]:
        return self.repository.list()
