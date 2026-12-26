from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
from sqlalchemy import case, func
from sqlalchemy.orm import Session
from datetime import date


def listar_dia_de_trabalho(session:Session,moto_id:int):
    historico_dia_de_trabalho = session.query(
        Dia_de_trabalho
    ).filter(
        Dia_de_trabalho.moto_id == moto_id
    ).all()

    return historico_dia_de_trabalho


def listar_dias_de_trabalho_periodo(session: Session, moto_id: int, data_inicio: date, data_fim: date):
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



def buscar_dia_de_trabalho_data(session:Session,moto_id:int,data:date):
    dia_de_trabalho = session.query(
        Dia_de_trabalho
    ).filter(
        Dia_de_trabalho.moto_id == moto_id,
        Dia_de_trabalho.data_trabalhada == data
    ).first()

    if not dia_de_trabalho:
        return None

    return dia_de_trabalho



def buscar_dia_de_trabalho_id(session:Session,moto_id:int,id:int):
    dia_de_trabalho = session.query(
        Dia_de_trabalho
    ).filter(
        Dia_de_trabalho.moto_id == moto_id,
        Dia_de_trabalho.id == id
    ).first()

    if not dia_de_trabalho:
        return None

    return dia_de_trabalho


def buscar_quilometragem_dia_de_trabalho_posterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
):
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
):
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
    return (
        session.query(func.max(Dia_de_trabalho.quilometragem_final))
        .filter(Dia_de_trabalho.moto_id == moto_id)
        .scalar()
    )


def buscar_ultima_quilometragem_ate_data(
    session,
    moto_id: int,
    data: date,
):
    dia_anterior = (
        session.query(Dia_de_trabalho)
        .filter(
            Dia_de_trabalho.moto_id == moto_id,
            Dia_de_trabalho.data_trabalhada < data,
        )
        .order_by(
            Dia_de_trabalho.data_trabalhada.desc(),
            Dia_de_trabalho.id.desc(),
        )
        .first()
    )

    if not dia_anterior:
        return None

    return dia_anterior.quilometragem_final


