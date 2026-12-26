from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.manutencao_model import Manutencao

def buscar_manutencao(session:Session,moto_id:int,id:int):
    manutencao = (
        session.query(Manutencao)
    .filter(
            Manutencao.id == id,
            Manutencao.moto_id == moto_id
        )
    .first()
    )

    return manutencao


def listar_manutencao(session:Session,moto_id:int):
    manutencoes =  session.query(Manutencao).filter(Manutencao.moto_id == moto_id).all()

    return manutencoes


def listar_manutencao_data(session:Session,moto_id:int,data:date):
    manutencoes =  session.query(Manutencao).filter(Manutencao.moto_id == moto_id, Manutencao.data_manutencao == data).all()

    return manutencoes


def listar_manutencoes_periodo(session: Session, moto_id: int, data_inicio: date, data_fim: date):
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
):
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
):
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
    return (
        session.query(func.max(Manutencao.quilometragem_manutencao))
        .filter(Manutencao.moto_id == moto_id)
        .scalar()
    )
