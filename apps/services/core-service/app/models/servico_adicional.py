import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.tutorial import Base


class ServicoAdicional(Base):
    __tablename__ = "servicos_adicionais"

    __table_args__ = (
        CheckConstraint(
            "preco >= 0",
            name="ck_servicos_adicionais_preco_nao_negativo",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    nome: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    preco: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )
