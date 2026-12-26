"""Consultas e atualizações de persistência para `Motoboy`."""

from sqlalchemy.orm import Session

from backend.app.models.moto_model import Moto
from backend.app.models.motoboy_model import Motoboy


def busca_motoboy_id(
    session: Session,
    motoboy_id: int,
    *,
    for_update: bool = False,
) -> Motoboy | None:
    """Busca um motoboy pelo ID, aplicando `FOR UPDATE` quando solicitado."""
    query = session.query(Motoboy).filter(Motoboy.id == motoboy_id)
    if for_update:
        query = query.with_for_update()
    return query.first()


def definir_moto_ativa_motoboy(
    session: Session,
    motoboy_id: int,
    moto: Moto,
    *,
    commit: bool = True,
) -> Motoboy | None:
    """Define a moto ativa do motoboy com bloqueio de linha para evitar corrida."""
    motoboy = (
        session.query(Motoboy)
        .filter(Motoboy.id == motoboy_id)
        .with_for_update()
        .first()
    )
    if not motoboy:
        return None

    motoboy.moto_ativa = moto.id
    if commit:
        session.commit()
        session.refresh(motoboy)
    else:
        session.flush()
    return motoboy


def consultar_motoboy_email(session: Session, email: str) -> Motoboy | None:
    """Busca um motoboy pelo e-mail normalizado."""
    return session.query(Motoboy).filter(Motoboy.email == email).first()
