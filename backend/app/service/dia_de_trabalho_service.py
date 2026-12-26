"""Regras de negócio para registro e gestão de dias de trabalho."""

from datetime import date

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
from backend.app.repository.base_repository import (
    atualizar_objeto,
    deletar_objeto,
    salvar_objeto,
)
from backend.app.repository.dia_de_trabalho_repositorio import (
    buscar_dia_de_trabalho_data,
    buscar_dia_de_trabalho_id,
    listar_dia_de_trabalho,
)
from backend.app.schermas.dia_de_trabalho_schermas import (
    DiaDeTrabalhoCreate,
    DiaDeTrabalhoUpdate,
)
from backend.app.security.depends import get_data
from backend.app.service.motoboy_service import busca_moto_ativa_service
from backend.app.service.quilometragem_service import (
    atualizar_quilometragem_service,
    recalcular_quilometragem_moto,
    validacao_quilometregem,
)


def registra_dia_de_trabalho_service(
    session: Session,
    dia: DiaDeTrabalhoCreate,
    motoboy_id: int,
) -> Dia_de_trabalho:
    """Registra um dia trabalhado garantindo unicidade por moto/data e hodômetro válido."""
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)
    data_trabalhada = dia.data_trabalhada or get_data()

    if dia.quilometragem_inicial >= dia.quilometragem_final:
        raise HTTPException(
            status_code=400,
            detail="A quilometragem inicial deve ser menor que a quilometragem final.",
        )

    dia_existente = buscar_dia_de_trabalho_data(
        session=session,
        moto_id=moto.id,
        data=data_trabalhada,
    )
    if dia_existente:
        raise HTTPException(status_code=409, detail="dia ja foi registrado")

    dia_de_trabalho = Dia_de_trabalho(
        data_trabalhada=data_trabalhada,
        quilometragem_inicial=dia.quilometragem_inicial,
        quilometragem_final=dia.quilometragem_final,
        ganho_bruto=dia.ganho_bruto,
        moto_id=moto.id,
    )

    validacao_quilometregem(
        moto_id=moto.id,
        data=data_trabalhada,
        km_nova=dia.quilometragem_final,
        km_inicial=dia.quilometragem_inicial,
        session=session,
    )

    try:
        if dia.quilometragem_final > moto.quilometragem:
            atualizar_quilometragem_service(
                moto=moto,
                km_nova=dia.quilometragem_final,
                session=session,
                commit=False,
            )
        novo_dia_trabalhado = salvar_objeto(session, dia_de_trabalho, commit=False)
        session.commit()
        session.refresh(novo_dia_trabalhado)
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="dia já foi registrado para esta moto",
        ) from exc
    except Exception:
        session.rollback()
        raise

    return novo_dia_trabalhado


def listar_dia_de_trabalho_service(
    session: Session,
    motoboy_id: int,
) -> list[Dia_de_trabalho]:
    """Lista todo o histórico de dias trabalhados da moto ativa."""
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)
    return listar_dia_de_trabalho(session=session, moto_id=moto.id) or []


def dia_de_trabalho_service(
    data: date,
    session: Session,
    motoboy_id: int,
) -> Dia_de_trabalho:
    """Busca o dia trabalhado da moto ativa em uma data ou levanta HTTP 404."""
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)
    dia_de_trabalho = buscar_dia_de_trabalho_data(
        session=session,
        data=data,
        moto_id=moto.id,
    )
    if not dia_de_trabalho:
        raise HTTPException(status_code=404, detail="nenhum dia encontrado")
    return dia_de_trabalho


def atualizar_dia_de_trabalho_service(
    session: Session,
    dia_id: int,
    motoboy_id: int,
    atualizacao: DiaDeTrabalhoUpdate,
) -> Dia_de_trabalho:
    """Atualiza um dia trabalhado revalidando cronologia e recalculando o hodômetro."""
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)
    dia = buscar_dia_de_trabalho_id(session=session, id=dia_id, moto_id=moto.id)
    if not dia:
        raise HTTPException(status_code=404, detail="nenhum dia encontrado")

    nova_km_inicial = (
        atualizacao.quilometragem_inicial
        if atualizacao.quilometragem_inicial is not None
        else dia.quilometragem_inicial
    )
    nova_km_final = (
        atualizacao.quilometragem_final
        if atualizacao.quilometragem_final is not None
        else dia.quilometragem_final
    )

    if nova_km_inicial >= nova_km_final:
        raise HTTPException(
            status_code=400,
            detail="A quilometragem inicial deve ser menor que a quilometragem final.",
        )

    validacao_quilometregem(
        moto_id=moto.id,
        data=dia.data_trabalhada,
        km_nova=nova_km_final,
        km_inicial=nova_km_inicial,
        session=session,
        excluir_tipo="dia",
        excluir_id=dia.id,
    )

    try:
        atualizar_objeto(
            session=session,
            objeto=dia,
            dados=atualizacao,
            campos_permitidos={
                "quilometragem_inicial",
                "quilometragem_final",
                "ganho_bruto",
            },
            commit=False,
        )
        recalcular_quilometragem_moto(session=session, moto=moto, commit=False)
        session.commit()
        session.refresh(dia)
    except Exception:
        session.rollback()
        raise

    return dia


def deletar_dia_de_trabalho_service(
    session: Session,
    dia: date,
    motoboy_id: int,
) -> Dia_de_trabalho:
    """Remove um dia trabalhado e recalcula o maior hodômetro da moto."""
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)
    dia_registro = buscar_dia_de_trabalho_data(
        session=session,
        data=dia,
        moto_id=moto.id,
    )
    if not dia_registro:
        raise HTTPException(status_code=404, detail="nenhum registro encontrado")

    try:
        deletar_objeto(session=session, objeto=dia_registro, commit=False)
        recalcular_quilometragem_moto(session=session, moto=moto, commit=False)
        session.commit()
    except Exception:
        session.rollback()
        raise

    return dia_registro
