from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.comodidade import Comodidade
from app.models.hotel import Hotel, hotel_comodidades


class HotelComodidadeRepository:
    """Acesso ao banco para associacoes N:M entre Hotel e Comodidade."""

    def __init__(self, db: Session):
        self.db = db

    def exists(self, hotel_id, comodidade_id) -> bool:
        stmt = select(hotel_comodidades.c.hotel_id).where(
            hotel_comodidades.c.hotel_id == hotel_id,
            hotel_comodidades.c.comodidade_id == comodidade_id,
        )
        return self.db.execute(stmt).first() is not None

    def list_by_hotel(self, hotel_id) -> list[Comodidade]:
        return (
            self.db.query(Comodidade)
            .join(
                hotel_comodidades,
                Comodidade.id == hotel_comodidades.c.comodidade_id,
            )
            .filter(hotel_comodidades.c.hotel_id == hotel_id)
            .order_by(Comodidade.nome)
            .all()
        )

    def associate(self, hotel: Hotel, comodidade: Comodidade) -> Comodidade:
        hotel.comodidades.append(comodidade)
        self.db.commit()
        self.db.refresh(comodidade)
        return comodidade

    def disassociate(self, hotel: Hotel, comodidade: Comodidade) -> None:
        hotel.comodidades.remove(comodidade)
        self.db.commit()
