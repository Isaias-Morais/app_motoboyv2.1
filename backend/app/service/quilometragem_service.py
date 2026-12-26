"""Regras cronológicas de validação, atualização e recálculo de hodômetro."""

from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.abastecimento_model import Abastecimento
from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
from backend.app.models.manutencao_model import Manutencao
from backend.app.models.moto_model import Moto
from backend.app.repository.abastecimento_repository import (
    buscar_maior_quilometragem_abastecimento,
    buscar_quilometragem_abastecimento_anterior,
    buscar_quilometragem_abastecimento_posterior,
)
from backend.app.repository.base_repository import atualizar_objeto
from backend.app.repository.dia_de_trabalho_repositorio import (
    buscar_dia_de_trabalho_data,
    buscar_maior_quilometragem_dia_de_trabalho,
    buscar_quilometragem_dia_de_trabalho_anterior,
    buscar_quilometragem_dia_de_trabalho_posterior,
)
from backend.app.repository.manutencao_repository import (
    buscar_maior_quilometragem_manutencao,
    buscar_quilometragem_manutencao_anterior,
    buscar_quilometragem_manutencao_posterior,
)
from backend.app.schermas.moto_scherma import MotoKmUpdate


def quilometragem_anterior(
    moto_id: int,
    data: date,
    session: Session,
    *,
    excluir_tipo: str | None = None,
    excluir_id: int | None = None,
):
    """Retorna o registro cronológico imediatamente anterior à data informada."""
    registro_manutencao_anter = buscar_quilometragem_manutencao_anterior(
        session=session,
        data=data,
        moto_id=moto_id,
        excluir_id=excluir_id if excluir_tipo == "manutencao" else None,
    )
    registro_abastecimento_anter = buscar_quilometragem_abastecimento_anterior(
        session=session,
        data=data,
        moto_id=moto_id,
        excluir_id=excluir_id if excluir_tipo == "abastecimento" else None,
    )
    registro_dia_anter = buscar_quilometragem_dia_de_trabalho_anterior(
        session=session,
        data=data,
        moto_id=moto_id,
        excluir_id=excluir_id if excluir_tipo == "dia" else None,
    )

    registros_anter = []
    if registro_manutencao_anter:
        registros_anter.append(
            (
                registro_manutencao_anter.data_manutencao,
                registro_manutencao_anter.quilometragem_manutencao,
                registro_manutencao_anter.id,
                registro_manutencao_anter,
            )
        )
    if registro_abastecimento_anter:
        registros_anter.append(
            (
                registro_abastecimento_anter.data_abastecimento,
                registro_abastecimento_anter.quilometragem_abastecimento,
                registro_abastecimento_anter.id,
                registro_abastecimento_anter,
            )
        )
    if registro_dia_anter:
        registros_anter.append(
            (
                registro_dia_anter.data_trabalhada,
                registro_dia_anter.quilometragem_final,
                registro_dia_anter.id,
                registro_dia_anter,
            )
        )

    if not registros_anter:
        return None
    return max(registros_anter, key=lambda x: (x[0], x[1], x[2]))[3]


def quilometragem_posterior(
    moto_id: int,
    data: date,
    session: Session,
    *,
    excluir_tipo: str | None = None,
    excluir_id: int | None = None,
):
    """Retorna o registro cronológico imediatamente posterior à data informada."""
    registro_manutencao_poster = buscar_quilometragem_manutencao_posterior(
        session=session,
        data=data,
        moto_id=moto_id,
        excluir_id=excluir_id if excluir_tipo == "manutencao" else None,
    )
    registro_abastecimento_poster = buscar_quilometragem_abastecimento_posterior(
        session=session,
        data=data,
        moto_id=moto_id,
        excluir_id=excluir_id if excluir_tipo == "abastecimento" else None,
    )
    registro_dia_poster = buscar_quilometragem_dia_de_trabalho_posterior(
        session=session,
        data=data,
        moto_id=moto_id,
        excluir_id=excluir_id if excluir_tipo == "dia" else None,
    )

    registros_poster = []
    if registro_manutencao_poster:
        registros_poster.append(
            (
                registro_manutencao_poster.data_manutencao,
                registro_manutencao_poster.quilometragem_manutencao,
                registro_manutencao_poster.id,
                registro_manutencao_poster,
            )
        )
    if registro_abastecimento_poster:
        registros_poster.append(
            (
                registro_abastecimento_poster.data_abastecimento,
                registro_abastecimento_poster.quilometragem_abastecimento,
                registro_abastecimento_poster.id,
                registro_abastecimento_poster,
            )
        )
    if registro_dia_poster:
        registros_poster.append(
            (
                registro_dia_poster.data_trabalhada,
                registro_dia_poster.quilometragem_inicial,
                registro_dia_poster.id,
                registro_dia_poster,
            )
        )

    if not registros_poster:
        return None
    return min(registros_poster, key=lambda x: (x[0], x[1], x[2]))[3]


def validacao_quilometregem(
    moto_id: int,
    data: date,
    km_nova: int,
    session: Session,
    *,
    km_inicial: int | None = None,
    excluir_tipo: str | None = None,
    excluir_id: int | None = None,
) -> bool:
    """Valida coerência da quilometragem contra registros anteriores, posteriores e da mesma data."""
    registro_anterior = quilometragem_anterior(
        moto_id=moto_id,
        data=data,
        session=session,
        excluir_tipo=excluir_tipo,
        excluir_id=excluir_id,
    )
    registro_posterior = quilometragem_posterior(
        moto_id=moto_id,
        data=data,
        session=session,
        excluir_tipo=excluir_tipo,
        excluir_id=excluir_id,
    )

    km_anterior = None
    if isinstance(registro_anterior, Manutencao):
        km_anterior = registro_anterior.quilometragem_manutencao
    elif isinstance(registro_anterior, Abastecimento):
        km_anterior = registro_anterior.quilometragem_abastecimento
    elif isinstance(registro_anterior, Dia_de_trabalho):
        km_anterior = registro_anterior.quilometragem_final

    km_posterior = None
    if isinstance(registro_posterior, Manutencao):
        km_posterior = registro_posterior.quilometragem_manutencao
    elif isinstance(registro_posterior, Abastecimento):
        km_posterior = registro_posterior.quilometragem_abastecimento
    elif isinstance(registro_posterior, Dia_de_trabalho):
        km_posterior = registro_posterior.quilometragem_inicial

    km_inferior = km_inicial if km_inicial is not None else km_nova

    if km_anterior is not None and km_inferior < km_anterior:
        raise HTTPException(
            status_code=400,
            detail="A quilometragem não pode ser menor que a do registro anterior.",
        )

    if km_posterior is not None and km_nova > km_posterior:
        raise HTTPException(
            status_code=400,
            detail="A quilometragem não pode ser maior que a do registro posterior.",
        )

    if km_inicial is None:
        dia_mesma_data = buscar_dia_de_trabalho_data(
            session=session, moto_id=moto_id, data=data
        )
        if (
            dia_mesma_data is not None
            and not (excluir_tipo == "dia" and excluir_id == dia_mesma_data.id)
            and km_nova < dia_mesma_data.quilometragem_inicial
        ):
            raise HTTPException(
                status_code=400,
                detail="A quilometragem não pode ser menor que a quilometragem inicial do dia trabalhado nesta data.",
            )

    return True


def recalcular_quilometragem_moto(
    session: Session,
    moto: Moto,
    *,
    commit: bool = True,
) -> Moto:
    """Atualiza o hodômetro da moto com o maior valor encontrado no histórico."""
    maior_dia = buscar_maior_quilometragem_dia_de_trabalho(
        session=session, moto_id=moto.id
    )
    maior_abastecimento = buscar_maior_quilometragem_abastecimento(
        session=session, moto_id=moto.id
    )
    maior_manutencao = buscar_maior_quilometragem_manutencao(
        session=session, moto_id=moto.id
    )

    maximos = [
        km
        for km in (maior_dia, maior_abastecimento, maior_manutencao)
        if km is not None
    ]
    if maximos:
        moto.quilometragem = max(maximos)

    if commit:
        session.commit()
        session.refresh(moto)
    else:
        session.flush()

    return moto


def atualizar_quilometragem_service(
    moto: Moto,
    km_nova: int,
    session: Session,
    *,
    commit: bool = True,
) -> Moto:
    """Incrementa o hodômetro da moto quando `km_nova` for maior que o valor atual."""
    if km_nova < moto.quilometragem:
        raise HTTPException(
            status_code=400,
            detail="A quilometragem não pode ser menor que a quilometragem atual da moto.",
        )

    if km_nova == moto.quilometragem:
        return moto

    return atualizar_objeto(
        session=session,
        objeto=moto,
        dados=MotoKmUpdate(quilometragem=km_nova),
        campos_permitidos={"quilometragem"},
        commit=commit,
    )
