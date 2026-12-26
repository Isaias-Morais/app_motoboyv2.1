from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.app.models.abastecimento_model import Abastecimento
from datetime import date
from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho

def buscar_abastecimento_id(session,moto_id,abastecimento_id:int):
    abastecimento = (
        session.query(
            Abastecimento
    ).filter(
            Abastecimento.id == abastecimento_id,
            Abastecimento.moto_id == moto_id
    ).first()
    )

    return abastecimento


def listar_abastecimento(session):
    abastecimentos = session.query(Abastecimento).all()
    return abastecimentos


def historico_abastecimentos(session:Session,moto_id:int):

    abastecimentos = session.query(
        Abastecimento
    ).filter(
        Abastecimento.moto_id == moto_id
    ).order_by(
        Abastecimento.data_abastecimento
    ).all()

    return abastecimentos


def listar_abastecimentos_periodo(session: Session, moto_id: int, data_inicio: date, data_fim: date):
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
    return (
        session.query(func.coalesce(func.sum(Abastecimento.valor), 0))
        .filter(
            Abastecimento.moto_id == moto_id,
            Abastecimento.data_abastecimento >= data_inicio,
            Abastecimento.data_abastecimento <= data_fim,
        )
        .scalar()
    )

def historico_abastecimentos_recentes(session:Session,moto_id:int,quantidade:int,data:date):

    abastecimentos = session.query(
        Abastecimento
    ).filter(
        Abastecimento.moto_id == moto_id,
        Abastecimento.data_abastecimento <= data
    ).order_by(
        Abastecimento.data_abastecimento.desc()
    ).limit(
        quantidade
    ).all()

    if not abastecimentos:
        return None

    return abastecimentos


def abastecimento_existe(session,moto_id,quilometragem):
    abastecimento:Abastecimento = session.query(
        Abastecimento
    ).filter(
        Abastecimento.moto_id == moto_id,
        Abastecimento.quilometragem_abastecimento == quilometragem
    ).first()

    return abastecimento is not None


def abstecimento_por_data(session:Session,moto_id:int,data:date):
    abastecimento:Abastecimento = session.query(
        Abastecimento
    ).filter(
        Abastecimento.moto_id == moto_id,
        Abastecimento.data_abastecimento == data
    ).all()

    return abastecimento


def buscar_quilometragem_abastecimento_posterior(
    session: Session,
    moto_id: int,
    data: date,
    *,
    excluir_id: int | None = None,
):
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
):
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
    return (
        session.query(func.max(Abastecimento.quilometragem_abastecimento))
        .filter(Abastecimento.moto_id == moto_id)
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

