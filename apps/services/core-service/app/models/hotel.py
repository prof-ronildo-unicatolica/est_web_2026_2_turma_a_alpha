from __future__ import annotations

import uuid
from typing import List

from sqlalchemy import JSON, Column, ForeignKey, String, Table
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.comodidade import Comodidade
from app.models.quarto import Quarto
from app.models.tarifa_temporada import TarifaTemporada
from app.models.tutorial import Base

hotel_comodidades = Table(
    "hotel_comodidades",
    Base.metadata,
    Column(
        "hotel_id",
        ForeignKey("hoteis.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "comodidade_id",
        ForeignKey("comodidades.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

class Cidade(Base):
    __tablename__ = "cidades"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    limite_territorial: Mapped[dict | None] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=True,
    )

    hoteis: Mapped[List["Hotel"]] = relationship(
        back_populates="cidade", cascade="all, delete-orphan"
    )


class Hotel(Base):
    __tablename__ = "hoteis"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)

    categoria_estrelas: Mapped[int | None] = mapped_column(
        nullable=True
    )

    cidade_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cidades.id", ondelete="CASCADE"), nullable=False
    )

    cidade: Mapped["Cidade"] = relationship(back_populates="hoteis")

    comodidades: Mapped[List["Comodidade"]] = relationship(
        secondary=hotel_comodidades,
        back_populates="hoteis",
    )

    quartos: Mapped[List["Quarto"]] = relationship(
        back_populates="hotel",
        cascade="all, delete-orphan",
    )

    tarifas_temporada: Mapped[List["TarifaTemporada"]] = relationship(
        "TarifaTemporada",
        back_populates="hotel",
        cascade="all, delete-orphan",
    )