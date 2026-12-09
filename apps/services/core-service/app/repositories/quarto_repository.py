from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.quarto import Quarto


class QuartoRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        hotel_id,
        numero: str,
        tipo: str,
        preco_diaria: Decimal,
        max_adultos: int,
        max_criancas: int = 0,
    ) -> Quarto:
        quarto = Quarto(
            hotel_id=hotel_id,
            numero=numero,
            tipo=tipo,
            preco_diaria=preco_diaria,
            max_adultos=max_adultos,
            max_criancas=max_criancas,
        )
        self.db.add(quarto)
        self.db.commit()
        self.db.refresh(quarto)
        return quarto

    def get_by_id(self, quarto_id) -> Quarto | None:
        return self.db.query(Quarto).filter(Quarto.id == quarto_id).first()

    def list(self) -> list[Quarto]:
        return self.db.query(Quarto).order_by(Quarto.numero).all()

    def list_by_hotel(self, hotel_id) -> list[Quarto]:
        return (
            self.db.query(Quarto)
            .filter(Quarto.hotel_id == hotel_id)
            .order_by(Quarto.numero)
            .all()
        )

    def update(self, quarto: Quarto, dados: dict) -> Quarto:
        for campo, valor in dados.items():
            setattr(quarto, campo, valor)

        self.db.commit()
        self.db.refresh(quarto)
        return quarto

    def delete(self, quarto: Quarto) -> None:
        self.db.delete(quarto)
        self.db.commit()
