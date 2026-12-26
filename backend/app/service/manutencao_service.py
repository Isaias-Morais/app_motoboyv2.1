"""Regras de negócio para registro e gestão de manutenções."""

from datetime import date

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.manutencao_model import Manutencao
from backend.app.repository.base_repository import (
    atualizar_objeto,
    deletar_objeto,
    salvar_objeto,
)
from backend.app.repository.manutencao_repository import (
    buscar_manutencao,
    listar_manutencao,
    listar_manutencao_data,
)
from backend.app.schermas.manutencao_schermas import (
    ManutencaoCreate,
    ManutencaoUpdate,
)
from backend.app.security.depends import get_data
from backend.app.service.motoboy_service import (
    busca_moto_ativa_service,
    buscar_motoboy_service,
)
from backend.app.service.quilometragem_service import (
    atualizar_quilometragem_service,
    recalcular_quilometragem_moto,
    validacao_quilometregem,
)


def registra_manutencao_service(
    manutencao: ManutencaoCreate,
    session: Session,
    motoboy_id: int,
) -> Manutencao:
    """Registra uma manutenção validando cronologia de hodômetro de forma atômica."""
    data = manutencao.data_manutencao or get_data()
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)

    nova_manutencao = Manutencao(
        data_manutencao=data,
        tipo=manutencao.tipo,
        descricao=manutencao.descricao,
        valor=manutencao.valor,
        quilometragem_manutencao=manutencao.quilometragem_manutencao,
        moto_id=moto.id,
    )

    validacao_quilometregem(
        moto_id=moto.id,
        data=data,
        km_nova=nova_manutencao.quilometragem_manutencao,
        session=session,
    )

    try:
        if nova_manutencao.quilometragem_manutencao > moto.quilometragem:
            atualizar_quilometragem_service(
                moto=moto,
                km_nova=nova_manutencao.quilometragem_manutencao,
                session=session,
                commit=False,
            )
        nova_manutencao = salvar_objeto(session, nova_manutencao, commit=False)
        session.commit()
        session.refresh(nova_manutencao)
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="conflito ao registrar manutenção",
        ) from exc
    except Exception:
        session.rollback()
        raise

    return nova_manutencao


def busca_manutencoes_moto_service(
    session: Session,
    motoboy_id: int,
) -> list[Manutencao]:
    """Lista todas as manutenções registradas para a moto ativa."""
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)
    return listar_manutencao(session=session, moto_id=moto.id) or []


def busca_manutencoes_moto_data_service(
    session: Session,
    motoboy_id: int,
    data: date,
) -> list[Manutencao]:
    """Lista as manutenções da moto ativa realizadas em uma data específica."""
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)
    return listar_manutencao_data(session=session, moto_id=moto.id, data=data) or []


def atualizar_manutencao_service(
    id_manutencao: int,
    manutencao_update: ManutencaoUpdate,
    session: Session,
    motoboy_id: int,
) -> Manutencao:
    """Atualiza valor, tipo e descrição de uma manutenção da moto ativa."""
    buscar_motoboy_service(session=session, motoboy_id=motoboy_id)
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)

    manutencao = buscar_manutencao(
        session=session,
        moto_id=moto.id,
        id=id_manutencao,
    )
    if not manutencao:
        raise HTTPException(status_code=404, detail="nenhum registro encontrado ")

    return atualizar_objeto(
        session=session,
        objeto=manutencao,
        dados=manutencao_update,
        campos_permitidos={"valor", "tipo", "descricao"},
    )


def deletar_manutencao_service(
    manutencao_id: int,
    session: Session,
    motoboy_id: int,
) -> Manutencao:
    """Remove uma manutenção e recalcula o maior hodômetro da moto."""
    buscar_motoboy_service(session=session, motoboy_id=motoboy_id)
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)

    manutencao = buscar_manutencao(
        session=session,
        moto_id=moto.id,
        id=manutencao_id,
    )
    if not manutencao:
        raise HTTPException(status_code=404, detail="nenhum registro encontrado ")

    try:
        deletar_objeto(session=session, objeto=manutencao, commit=False)
        recalcular_quilometragem_moto(session=session, moto=moto, commit=False)
        session.commit()
    except Exception:
        session.rollback()
        raise

    return manutencao
