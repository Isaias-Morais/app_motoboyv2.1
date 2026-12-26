"""Regras de negócio para cadastro, atualização e remoção de motos."""

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.moto_model import Moto
from backend.app.repository.base_repository import (
    atualizar_objeto,
    deletar_objeto,
    salvar_objeto,
)
from backend.app.repository.moto_repository import busca_moto, listar_moto
from backend.app.repository.motoboy_repository import (
    busca_motoboy_id,
    definir_moto_ativa_motoboy,
)
from backend.app.schermas.moto_scherma import MotoCreate, MotoUpdate
from backend.app.service.motoboy_service import buscar_motoboy_service


def registra_moto(moto: MotoCreate, session: Session, motoboy_id: int) -> Moto:
    """Cadastra uma nova moto e a ativa automaticamente se for a primeira."""
    nova_moto = Moto(
        marca=moto.marca,
        modelo=moto.modelo,
        ano=moto.ano,
        quilometragem=moto.quilometragem,
        consumo=moto.consumo,
        motoboy_id=motoboy_id,
    )

    try:
        salvar_objeto(session, nova_moto, commit=False)

        # Bloqueia o registro do motoboy para evitar corrida ao definir a primeira moto ativa.
        motoboy = busca_motoboy_id(
            session=session,
            motoboy_id=motoboy_id,
            for_update=True,
        )
        if motoboy and motoboy.moto_ativa is None:
            definir_moto_ativa_motoboy(
                session=session,
                motoboy_id=motoboy_id,
                moto=nova_moto,
                commit=False,
            )

        session.commit()
        session.refresh(nova_moto)
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="erro de integridade ao registrar moto",
        ) from exc
    except Exception:
        session.rollback()
        raise

    return nova_moto


def busca_motos_motoboy_service(session: Session, motoboy_id: int) -> list[Moto]:
    """Lista todas as motos cadastradas pelo motoboy autenticado."""
    if not busca_motoboy_id(session=session, motoboy_id=motoboy_id):
        raise HTTPException(status_code=404, detail="motoboy invalido")
    return listar_moto(session=session, id=motoboy_id)


def busca_moto_id_service(
    session: Session,
    motoboy_id: int,
    moto_id: int,
) -> Moto:
    """Retorna uma moto específica garantindo posse pelo motoboy autenticado."""
    if not busca_motoboy_id(session=session, motoboy_id=motoboy_id):
        raise HTTPException(status_code=404, detail="motoboy invalido")

    moto = busca_moto(session=session, id_motoboy=motoboy_id, id_moto=moto_id)
    if not moto:
        raise HTTPException(
            status_code=404,
            detail="nenhuma moto com esse id vinculado ao motoboy",
        )
    return moto


def atualizar_moto_service(
    session: Session,
    motoboy_id: int,
    moto_id: int,
    moto_update: MotoUpdate,
) -> Moto:
    """Atualiza marca, modelo e ano de uma moto pertencente ao motoboy."""
    buscar_motoboy_service(session=session, motoboy_id=motoboy_id)
    moto = busca_moto_id_service(
        session=session,
        motoboy_id=motoboy_id,
        moto_id=moto_id,
    )
    return atualizar_objeto(
        session=session,
        objeto=moto,
        dados=moto_update,
        campos_permitidos={"marca", "modelo", "ano"},
    )


def deletar_moto_service(
    session: Session,
    moto_id: int,
    motoboy_id: int,
) -> Moto:
    """Remove uma moto não ativa com bloqueio de linha no motoboy."""
    motoboy = buscar_motoboy_service(
        session=session,
        motoboy_id=motoboy_id,
        for_update=True,
    )
    moto = busca_moto(session=session, id_motoboy=motoboy_id, id_moto=moto_id)
    if not moto:
        raise HTTPException(status_code=404, detail="moto nao encontrada")

    if motoboy.moto_ativa == moto.id:
        raise HTTPException(
            status_code=400,
            detail="Não é possível excluir a moto ativa. Ative outra moto antes de excluir esta.",
        )

    return deletar_objeto(session=session, objeto=moto)
