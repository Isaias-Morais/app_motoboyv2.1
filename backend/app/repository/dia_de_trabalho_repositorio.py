"""Consultas e agregações de persistência para `Dia_de_trabalho`."""

from datetime import date

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho


def listar_dia_de_trabalho(session: Session, moto_id: int) -> list[Dia_de_trabalho]:
    """Lista todo o histórico de dias trabalhados da moto."""
    return (
        session.query(Dia_de_trabalho)
        .filter(Dia_de_trabalho.moto_id == moto_id)
        .all()
    )


def listar_dias_de_trabalho_periodo(
    session: Session,
    moto_id: int,
    data_inicio: date,
    data_fim: date,
) -> list[Dia_de_trabalho]:
    """Lista dias trabalhados da moto no intervalo inclusivo de datas."""
    return (
        session.query(Dia_de_trabalho)
        .filter(
            Dia_de_trabalho.moto_id == moto_id,
            Dia_de_trabalho.data_trabalhada >= data_inicio,
            Dia_de_trabalho.data_trabalhada <= data_fim,
        )
        .order_by(Dia_de_trabalho.data_trabalhada.asc())
        .all()
    )


def resumir_dias_de_trabalho_periodo(
    session: Session,
    moto_id: int,
    data_inicio: date,
    data_fim: date,
):
    """Agrega via SQL total de dias, ganhos brutos e quilometragem no período."""
    total_dias, ganhos, km_rodados = (
        session.query(
            func.count(Dia_de_trabalho.id),
            func.coalesce(func.sum(Dia_de_trabalho.ganho_bruto), 0),
            func.coalesce(
                func.sum(
                    case(
                        (
                            Dia_de_trabalho.quilometragem_final
                            > Dia_de_trabalho.quilometragem_inicial,
                            Dia_de_trabalho.quilometragem_final
                            - Dia_de_trabalho.quilometragem_inicial,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .filter(
            Dia_de_trabalho.moto_id == moto_id,
            Dia_de_trabalho.data_trabalhada >= data_inicio,
            Dia_de_trabalho.data_trabalhada <= data_fim,
        )
        .one()
    )
    return int(total_dias), ganhos, int(km_rodados)


def buscar_dia_de_trabalho_data(
    session: Session,
    moto_id: int,
    data: date,
) -> Dia_de_trabalho | None:
    """Busca o dia trabalhado da moto na data especificada."""
    return (
        session.query(Dia_de_trabalho)
        .filter(
            Dia_de_trabalho.moto_id == moto_id,
            Dia_de_trabalho.data_trabalhada == data,
        )
        .first()
    )


def buscar_dia_de_trabalho_id(
    session: Session,
    moto_id: int,
    id: int,
) -> Dia_de_trabalho | None:
    """Busca um dia trabalhado pelo ID restrito à moto informada."""
    return (
        session.query(Dia_de_trabalho)
        .filter(
            Dia_de_trabalho.moto_id == moto_id,
            Dia_de_trabalho.id == id,
        )
        .first()
    )


def buscar_quilometragem_dia_de_trabalho_posterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
) -> Dia_de_trabalho | None:
    """Retorna o primeiro dia trabalhado posterior à data informada."""
    query = session.query(Dia_de_trabalho).filter(
        Dia_de_trabalho.moto_id == moto_id,
        Dia_de_trabalho.data_trabalhada > data,
    )
    if excluir_id is not None:
        query = query.filter(Dia_de_trabalho.id != excluir_id)

    return query.order_by(
        Dia_de_trabalho.data_trabalhada.asc(),
        Dia_de_trabalho.quilometragem_inicial.asc(),
        Dia_de_trabalho.id.asc(),
    ).first()


def buscar_quilometragem_dia_de_trabalho_anterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
) -> Dia_de_trabalho | None:
    """Retorna o dia trabalhado mais recente anterior à data informada."""
    query = session.query(Dia_de_trabalho).filter(
        Dia_de_trabalho.moto_id == moto_id,
        Dia_de_trabalho.data_trabalhada < data,
    )
    if excluir_id is not None:
        query = query.filter(Dia_de_trabalho.id != excluir_id)

    return query.order_by(
        Dia_de_trabalho.data_trabalhada.desc(),
        Dia_de_trabalho.quilometragem_final.desc(),
        Dia_de_trabalho.id.desc(),
    ).first()


def buscar_maior_quilometragem_dia_de_trabalho(
    session: Session,
    moto_id: int,
) -> int | None:
    """Retorna a maior quilometragem final registrada nos dias trabalhados."""
    return (
        session.query(func.max(Dia_de_trabalho.quilometragem_final))
        .filter(Dia_de_trabalho.moto_id == moto_id)
        .scalar()
    )
