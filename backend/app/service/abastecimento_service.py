from fastapi import HTTPException
from backend.app.models.abastecimento_model import Abastecimento
from backend.app.models.moto_model import Moto
from backend.app.repository.base_repository import salvar_objeto, atualizar_objeto, deletar_objeto
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend.app.security.depends import get_data
from backend.app.service.quilometragem_service import (
    atualizar_quilometragem_service,
    recalcular_quilometragem_moto,
    validacao_quilometregem,
)
from backend.app.service.motoboy_service import busca_moto_ativa_service, buscar_motoboy_service
from backend.app.schermas.abastecimento_schermas import *
from backend.app.repository.abastecimento_repository import *
from datetime import date


def registra_abastecimento_service(abastecimento:AbastecimentoCreate,session:Session,motoboy_id:int):
    data = abastecimento.data
    if not data:
        data = get_data()

    moto:Moto = busca_moto_ativa_service(session=session,motoboy_id=motoboy_id)
    if not moto:
        raise HTTPException(status_code=404, detail='nenhuma moto encontrada ')

    novo_abastecimento = Abastecimento(
            data_abastecimento=data,
            posto=abastecimento.posto,
            litros=abastecimento.litros,
            valor=abastecimento.valor,
            tanque_completo=abastecimento.tanque_completo,
            quilometragem_abastecimento=abastecimento.quilometragem_abastecimento,
            moto_id=moto.id
        )

    if not abastecimento_existe(session, moto.id, abastecimento.quilometragem_abastecimento):

        validacao_quilometregem(moto_id=moto.id, data=data, km_nova=abastecimento.quilometragem_abastecimento, session=session)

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
        except IntegrityError:
            session.rollback()
            raise HTTPException(status_code=409, detail='abastecimento ja existente')
        except Exception:
            session.rollback()
            raise

        return novo_abastecimento
    else:
        raise HTTPException(status_code=409, detail='abastecimento ja existente')


def listar_abastecimentos_service(session:Session,motoboy_id:int):

    moto:Moto = busca_moto_ativa_service(session,motoboy_id)

    lista = historico_abastecimentos(session=session,moto_id=moto.id)

    return lista or []


def abastecimento_por_data_service(session:Session,motoboy_id:int,data:date):
    if not data:
        data = get_data()

    moto: Moto = busca_moto_ativa_service(session, motoboy_id)

    lista = abstecimento_por_data(session=session, moto_id=moto.id,data=data)

    return lista or []



def atualizar_abastecimento_service(
        session:Session,
        motoboy_id:int,
        abastecimento_id:int,
        abastecimento_update:AbastecimentoUpdate
    ):

    buscar_motoboy_service(session=session,motoboy_id=motoboy_id)

    moto:Moto = busca_moto_ativa_service(session=session,motoboy_id=motoboy_id)

    abastecimento = buscar_abastecimento_id(session=session,abastecimento_id=abastecimento_id,moto_id=moto.id)

    if not abastecimento:
        raise HTTPException(status_code=404, detail='nenhum registro encontrado ')

    return atualizar_objeto(
        session=session,
        objeto=abastecimento,
        dados=abastecimento_update,
        campos_permitidos={"posto", "litros", "valor", "tanque_completo"},
    )



def deletar_abastecimento_service(session:Session,motoboy_id:int,abastecimento_id:int):

    buscar_motoboy_service(session,motoboy_id)

    moto:Moto = busca_moto_ativa_service(session,motoboy_id)

    abastecimento : Abastecimento = buscar_abastecimento_id(session=session,abastecimento_id=abastecimento_id,moto_id=moto.id)

    if not abastecimento:
        raise HTTPException(status_code=404, detail='nenhum registro encontrado ')

    try:
        deletar_objeto(session=session,objeto=abastecimento,commit=False)
        recalcular_quilometragem_moto(session=session,moto=moto,commit=False)
        session.commit()
    except Exception:
        session.rollback()
        raise

    return abastecimento
