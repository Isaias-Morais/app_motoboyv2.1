"""Consultas de persistência para `Moto`."""

from sqlalchemy.orm import Session

from backend.app.models.moto_model import Moto


def listar_moto(session: Session, id: int) -> list[Moto]:
    """Lista todas as motos pertencentes a um motoboy."""
    return session.query(Moto).filter(Moto.motoboy_id == id).all()


def busca_moto(
    session: Session,
    id_moto: int,
    id_motoboy: int,
) -> Moto | None:
    """Busca uma moto pelo ID garantindo que pertença ao motoboy informado."""
    return (
        session.query(Moto)
        .filter(
            Moto.id == id_moto,
            Moto.motoboy_id == id_motoboy,
        )
        .first()
    )
