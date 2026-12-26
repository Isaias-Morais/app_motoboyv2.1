from fastapi import HTTPException
from backend.app.repository.base_repository import salvar_objeto, atualizar_objeto, deletar_objeto
from backend.app.schermas.moto_scherma import MotoCreate, MotoUpdate
from backend.app.service.motoboy_service import buscar_motoboy_service
from backend.app.repository.motoboy_repository import busca_motoboy_id,definir_moto_ativa_motoboy
from backend.app.models.moto_model import Moto
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend.app.repository.moto_repository import *



def registra_moto(moto:MotoCreate,session:Session,motoboy_id:int):

    if not moto:
        raise HTTPException(status_code=404,detail='moto não existe ')

    moto = Moto(
        marca=moto.marca,
        modelo=moto.modelo,
        ano=moto.ano,
        quilometragem=moto.quilometragem,
        consumo=moto.consumo,
        motoboy_id=motoboy_id
    )

    try:
        salvar_objeto(session, moto, commit=False)

        # A primeira moto cadastrada é a moto usada pelo painel e pelos registros.
        motoboy = busca_motoboy_id(session=session, motoboy_id=motoboy_id)
        if motoboy and motoboy.moto_ativa is None:
            definir_moto_ativa_motoboy(
                session=session,
                motoboy_id=motoboy_id,
                moto=moto,
                commit=False,
            )

        session.commit()
        session.refresh(moto)
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail='erro de integridade ao registrar moto')
    except Exception:
        session.rollback()
        raise

    return moto


def busca_motos_motoboy_service(session:Session,motoboy_id:int):

    if not busca_motoboy_id(session=session,motoboy_id=motoboy_id):
        raise HTTPException(status_code=404,detail='motoboy invalido')

    return listar_moto(session=session,id=motoboy_id)



def busca_moto_id_service(session:Session,motoboy_id:int,moto_id:int):

    if not busca_motoboy_id(session=session,motoboy_id=motoboy_id):
        raise HTTPException(status_code=404,detail='motoboy invalido')

    moto:Moto = busca_moto(session=session,id_motoboy=motoboy_id,id_moto=moto_id)

    if not moto:
        raise HTTPException(status_code=404,detail='nenhuma moto com esse id vinculado ao motoboy')

    if moto.motoboy_id != motoboy_id:
        raise HTTPException(status_code=404,detail='moto nao vinculada ao motoboy')

    return moto



def atualizar_moto_service(session:Session,motoboy_id:int,moto_id:int,moto_update:MotoUpdate):

    buscar_motoboy_service(session=session,motoboy_id=motoboy_id)

    moto = busca_moto_id_service(session=session,motoboy_id=motoboy_id,moto_id=moto_id)

    return atualizar_objeto(
        session=session,
        objeto=moto,
        dados=moto_update,
        campos_permitidos={"marca", "modelo", "ano"},
    )


def deletar_moto_service(session:Session,moto_id:int,motoboy_id:int):

    motoboy = buscar_motoboy_service(session=session,motoboy_id=motoboy_id)

    moto : Moto = busca_moto(session=session,id_motoboy=motoboy_id,id_moto=moto_id)

    if not moto:
        raise HTTPException(status_code=404,detail='moto nao encontrada')

    if motoboy.moto_ativa == moto.id:
        raise HTTPException(
            status_code=400,
            detail='Não é possível excluir a moto ativa. Ative outra moto antes de excluir esta.'
        )

    return deletar_objeto(session=session,objeto=moto)


