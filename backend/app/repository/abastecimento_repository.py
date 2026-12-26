"""Consultas e agregações de persistência para `Abastecimento`."""

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.abastecimento_model import Abastecimento


def buscar_abastecimento_id(
    session: Session,
    moto_id: int,
    abastecimento_id: int,
) -> Abastecimento | None:
    """Busca um abastecimento pelo ID restrito à moto informada."""
    return (
        session.query(Abastecimento)
        .filter(
            Abastecimento.id == abastecimento_id,
            Abastecimento.moto_id == moto_id,
        )
        .first()
    )


def historico_abastecimentos(session: Session, moto_id: int) -> list[Abastecimento]:
    """Lista os abastecimentos da moto ordenados cronologicamente."""
    return (
        session.query(Abastecimento)
        .filter(Abastecimento.moto_id == moto_id)
        .order_by(Abastecimento.data_abastecimento)
        .all()
    )


def listar_abastecimentos_periodo(
    session: Session,
    moto_id: int,
    data_inicio: date,
    data_fim: date,
) -> list[Abastecimento]:
    """Lista os abastecimentos da moto no intervalo inclusivo de datas."""
    return (
        session.query(Abastecimento)
        .filter(
            Abastecimento.moto_id == moto_id,
            Abastecimento.data_abastecimento >= data_inicio,
            Abastecimento.data_abastecimento <= data_fim,
        )
        .all()
    )


def somar_abastecimentos_periodo(
    session: Session,
    moto_id: int,
    data_inicio: date,
    data_fim: date,
):
    """Retorna a soma SQL dos valores de abastecimento no período informado."""
    return (
        session.query(func.coalesce(func.sum(Abastecimento.valor), 0))
        .filter(
            Abastecimento.moto_id == moto_id,
            Abastecimento.data_abastecimento >= data_inicio,
            Abastecimento.data_abastecimento <= data_fim,
        )
        .scalar()
    )


def abastecimento_existe(
    session: Session,
    moto_id: int,
    quilometragem: int,
) -> bool:
    """Verifica se já existe abastecimento com a mesma quilometragem para a moto."""
    abastecimento = (
        session.query(Abastecimento.id)
        .filter(
            Abastecimento.moto_id == moto_id,
            Abastecimento.quilometragem_abastecimento == quilometragem,
        )
        .first()
    )
    return abastecimento is not None


def abstecimento_por_data(
    session: Session,
    moto_id: int,
    data: date,
) -> list[Abastecimento]:
    """Lista abastecimentos da moto registrados na data informada."""
    return (
        session.query(Abastecimento)
        .filter(
            Abastecimento.moto_id == moto_id,
            Abastecimento.data_abastecimento == data,
        )
        .all()
    )


def buscar_quilometragem_abastecimento_posterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
) -> Abastecimento | None:
    """Retorna o primeiro abastecimento posterior à data informada."""
    query = session.query(Abastecimento).filter(
        Abastecimento.moto_id == moto_id,
        Abastecimento.data_abastecimento > data,
    )
    if excluir_id is not None:
        query = query.filter(Abastecimento.id != excluir_id)

    return query.order_by(
        Abastecimento.data_abastecimento.asc(),
        Abastecimento.quilometragem_abastecimento.asc(),
        Abastecimento.id.asc(),
    ).first()


def buscar_quilometragem_abastecimento_anterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
) -> Abastecimento | None:
    """Retorna o abastecimento mais recente anterior à data informada."""
    query = session.query(Abastecimento).filter(
        Abastecimento.moto_id == moto_id,
        Abastecimento.data_abastecimento < data,
    )
    if excluir_id is not None:
        query = query.filter(Abastecimento.id != excluir_id)

    return query.order_by(
        Abastecimento.data_abastecimento.desc(),
        Abastecimento.quilometragem_abastecimento.desc(),
        Abastecimento.id.desc(),
    ).first()


def buscar_maior_quilometragem_abastecimento(
    session: Session,
    moto_id: int,
) -> int | None:
    """Retorna a maior quilometragem registrada em abastecimentos da moto."""
    return (
        session.query(func.max(Abastecimento.quilometragem_abastecimento))
        .filter(Abastecimento.moto_id == moto_id)
        .scalar()
    )
