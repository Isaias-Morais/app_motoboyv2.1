"""Regras de negócio para registro e gestão de abastecimentos."""

from datetime import date

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.abastecimento_model import Abastecimento
from backend.app.repository.abastecimento_repository import (
    abastecimento_existe,
    abstecimento_por_data,
    buscar_abastecimento_id,
    historico_abastecimentos,
)
from backend.app.repository.base_repository import (
    atualizar_objeto,
    deletar_objeto,
    salvar_objeto,
)
from backend.app.schermas.abastecimento_schermas import (
    AbastecimentoCreate,
    AbastecimentoUpdate,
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


def registra_abastecimento_service(
    abastecimento: AbastecimentoCreate,
    session: Session,
    motoboy_id: int,
) -> Abastecimento:
    """Registra um abastecimento validando unicidade e cronologia de hodômetro."""
    data = abastecimento.data or get_data()
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)

    if abastecimento_existe(session, moto.id, abastecimento.quilometragem_abastecimento):
        raise HTTPException(status_code=409, detail="abastecimento ja existente")

    validacao_quilometregem(
        moto_id=moto.id,
        data=data,
        km_nova=abastecimento.quilometragem_abastecimento,
        session=session,
    )

    novo_abastecimento = Abastecimento(
        data_abastecimento=data,
        posto=abastecimento.posto,
        litros=abastecimento.litros,
        valor=abastecimento.valor,
        tanque_completo=abastecimento.tanque_completo,
        quilometragem_abastecimento=abastecimento.quilometragem_abastecimento,
        moto_id=moto.id,
    )

    try:
        if abastecimento.quilometragem_abastecimento > moto.quilometragem:
            atualizar_quilometragem_service(
                moto=moto,
                km_nova=abastecimento.quilometragem_abastecimento,
                session=session,
                commit=False,
            )

        novo_abastecimento = salvar_objeto(session, novo_abastecimento, commit=False)
        session.commit()
        session.refresh(novo_abastecimento)
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="abastecimento ja existente") from exc
    except Exception:
        session.rollback()
        raise

    return novo_abastecimento


def listar_abastecimentos_service(
    session: Session,
    motoboy_id: int,
) -> list[Abastecimento]:
    """Lista os abastecimentos da moto ativa do motoboy."""
    moto = busca_moto_ativa_service(session, motoboy_id)
    return historico_abastecimentos(session=session, moto_id=moto.id) or []


def abastecimento_por_data_service(
    session: Session,
    motoboy_id: int,
    data: date,
) -> list[Abastecimento]:
    """Lista abastecimentos da moto ativa registrados em uma data específica."""
    data_filtro = data or get_data()
    moto = busca_moto_ativa_service(session, motoboy_id)
    return abstecimento_por_data(session=session, moto_id=moto.id, data=data_filtro) or []


def atualizar_abastecimento_service(
    session: Session,
    motoboy_id: int,
    abastecimento_id: int,
    abastecimento_update: AbastecimentoUpdate,
) -> Abastecimento:
    """Atualiza dados editáveis de um abastecimento pertencente à moto ativa."""
    buscar_motoboy_service(session=session, motoboy_id=motoboy_id)
    moto = busca_moto_ativa_service(session=session, motoboy_id=motoboy_id)

    abastecimento = buscar_abastecimento_id(
        session=session,
        abastecimento_id=abastecimento_id,
        moto_id=moto.id,
    )
    if not abastecimento:
        raise HTTPException(status_code=404, detail="nenhum registro encontrado ")

    return atualizar_objeto(
        session=session,
        objeto=abastecimento,
        dados=abastecimento_update,
        campos_permitidos={"posto", "litros", "valor", "tanque_completo"},
    )


def deletar_abastecimento_service(
    session: Session,
    motoboy_id: int,
    abastecimento_id: int,
) -> Abastecimento:
    """Remove um abastecimento e recalcula o maior hodômetro da moto."""
    buscar_motoboy_service(session, motoboy_id)
    moto = busca_moto_ativa_service(session, motoboy_id)

    abastecimento = buscar_abastecimento_id(
        session=session,
        abastecimento_id=abastecimento_id,
        moto_id=moto.id,
    )
    if not abastecimento:
        raise HTTPException(status_code=404, detail="nenhum registro encontrado ")

    try:
        deletar_objeto(session=session, objeto=abastecimento, commit=False)
        recalcular_quilometragem_moto(session=session, moto=moto, commit=False)
        session.commit()
    except Exception:
        session.rollback()
        raise

    return abastecimento
