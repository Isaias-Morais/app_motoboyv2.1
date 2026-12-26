"""Consultas e agregações de persistência para `Manutencao`."""

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.manutencao_model import Manutencao


def buscar_manutencao(
    session: Session,
    moto_id: int,
    id: int,
) -> Manutencao | None:
    """Busca uma manutenção pelo ID restrita à moto informada."""
    return (
        session.query(Manutencao)
        .filter(
            Manutencao.id == id,
            Manutencao.moto_id == moto_id,
        )
        .first()
    )


def listar_manutencao(session: Session, moto_id: int) -> list[Manutencao]:
    """Lista todas as manutenções registradas para a moto."""
    return session.query(Manutencao).filter(Manutencao.moto_id == moto_id).all()


def listar_manutencao_data(
    session: Session,
    moto_id: int,
    data: date,
) -> list[Manutencao]:
    """Lista as manutenções da moto registradas na data informada."""
    return (
        session.query(Manutencao)
        .filter(
            Manutencao.moto_id == moto_id,
            Manutencao.data_manutencao == data,
        )
        .all()
    )


def listar_manutencoes_periodo(
    session: Session,
    moto_id: int,
    data_inicio: date,
    data_fim: date,
) -> list[Manutencao]:
    """Lista as manutenções da moto no intervalo inclusivo de datas."""
    return (
        session.query(Manutencao)
        .filter(
            Manutencao.moto_id == moto_id,
            Manutencao.data_manutencao >= data_inicio,
            Manutencao.data_manutencao <= data_fim,
        )
        .all()
    )


def somar_manutencoes_periodo(
    session: Session,
    moto_id: int,
    data_inicio: date,
    data_fim: date,
):
    """Retorna a soma SQL dos valores de manutenção no período informado."""
    return (
        session.query(func.coalesce(func.sum(Manutencao.valor), 0))
        .filter(
            Manutencao.moto_id == moto_id,
            Manutencao.data_manutencao >= data_inicio,
            Manutencao.data_manutencao <= data_fim,
        )
        .scalar()
    )


def buscar_quilometragem_manutencao_posterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
) -> Manutencao | None:
    """Retorna a primeira manutenção posterior à data informada."""
    query = session.query(Manutencao).filter(
        Manutencao.moto_id == moto_id,
        Manutencao.data_manutencao > data,
    )
    if excluir_id is not None:
        query = query.filter(Manutencao.id != excluir_id)

    return query.order_by(
        Manutencao.data_manutencao.asc(),
        Manutencao.quilometragem_manutencao.asc(),
        Manutencao.id.asc(),
    ).first()


def buscar_quilometragem_manutencao_anterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
) -> Manutencao | None:
    """Retorna a manutenção mais recente anterior à data informada."""
    query = session.query(Manutencao).filter(
        Manutencao.moto_id == moto_id,
        Manutencao.data_manutencao < data,
    )
    if excluir_id is not None:
        query = query.filter(Manutencao.id != excluir_id)

    return query.order_by(
        Manutencao.data_manutencao.desc(),
        Manutencao.quilometragem_manutencao.desc(),
        Manutencao.id.desc(),
    ).first()


def buscar_maior_quilometragem_manutencao(
    session: Session,
    moto_id: int,
) -> int | None:
    """Retorna a maior quilometragem registrada em manutenções da moto."""
    return (
        session.query(func.max(Manutencao.quilometragem_manutencao))
        .filter(Manutencao.moto_id == moto_id)
        .scalar()
    )
