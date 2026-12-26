"""Regras de negócio de cadastro, autenticação e gestão de motoboys."""

from fastapi import HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.motoboy_model import Motoboy
from backend.app.repository.base_repository import atualizar_objeto, salvar_objeto
from backend.app.repository.moto_repository import busca_moto
from backend.app.repository.motoboy_repository import (
    busca_motoboy_id,
    consultar_motoboy_email,
    definir_moto_ativa_motoboy,
)
from backend.app.schermas.motoboy_scherma import (
    MotoboyCreate,
    MotoboyPassUpdate,
    MotoboyUpdate,
)
from backend.app.security.hash import (
    DUMMY_HASH,
    gerar_hash,
    precisa_rehash,
    verificar_senha,
)
from backend.app.security.jwt import criar_token


def registrar_motoboy(session: Session, motoboy: MotoboyCreate) -> Motoboy:
    """Registra um novo motoboy com e-mail normalizado e senha Argon2."""
    if motoboy.idade is None or motoboy.idade < 18:
        raise HTTPException(status_code=403, detail="idade insuficiente")

    email = motoboy.email.strip().lower()
    nome = motoboy.nome.strip()

    if consultar_motoboy_email(session, email):
        raise HTTPException(
            status_code=409,
            detail="Já existe um motoboy cadastrado com este e-mail.",
        )

    motoboy_db = Motoboy(
        nome=nome,
        idade=motoboy.idade,
        email=email,
        senha=gerar_hash(motoboy.senha),
    )

    try:
        return salvar_objeto(session, motoboy_db)
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Já existe um motoboy cadastrado com este e-mail.",
        ) from exc


def login_user(user: OAuth2PasswordRequestForm, session: Session) -> dict[str, str]:
    """Autentica credenciais, aplica re-hash transparente e emite JWT."""
    email = (user.username or "").strip().lower()
    usuario = consultar_motoboy_email(session, email)

    if not usuario:
        verificar_senha(user.password, DUMMY_HASH)
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verificar_senha(user.password, usuario.senha):
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if precisa_rehash(usuario.senha):
        usuario.senha = gerar_hash(user.password)
        try:
            session.commit()
            session.refresh(usuario)
        except Exception:
            session.rollback()
            raise

    token = criar_token({"sub": str(usuario.id), "tv": usuario.token_version})
    return {
        "access_token": token,
        "token_type": "bearer",
    }


def definir_moto_ativa_service(
    session: Session,
    motoboy_id: int,
    moto_id: int,
) -> Motoboy:
    """Atualiza a moto ativa do motoboy com bloqueio de linha."""
    moto = busca_moto(session=session, id_motoboy=motoboy_id, id_moto=moto_id)
    if not moto:
        raise HTTPException(status_code=404, detail="moto invalida")

    motoboy = definir_moto_ativa_motoboy(
        session=session,
        motoboy_id=motoboy_id,
        moto=moto,
    )
    if not motoboy:
        raise HTTPException(status_code=404, detail="motoboy nao existe")
    return motoboy


def buscar_motoboy_service(
    session: Session,
    motoboy_id: int,
    *,
    for_update: bool = False,
) -> Motoboy:
    """Busca um motoboy pelo ID ou levanta HTTP 404."""
    motoboy = busca_motoboy_id(
        session=session,
        motoboy_id=motoboy_id,
        for_update=for_update,
    )
    if not motoboy:
        raise HTTPException(status_code=404, detail="motoboy nao existe")
    return motoboy


def busca_moto_ativa_service(session: Session, motoboy_id: int):
    """Retorna a moto ativa do motoboy autenticado ou levanta HTTP 404."""
    motoboy = buscar_motoboy_service(session=session, motoboy_id=motoboy_id)
    moto = busca_moto(
        session=session,
        id_motoboy=motoboy_id,
        id_moto=motoboy.moto_ativa,
    )
    if not moto:
        raise HTTPException(status_code=404, detail="moto não encontrada")
    return moto


def atualizar_dados_motoboy(
    session: Session,
    motoboy_id: int,
    motoboy_update: MotoboyUpdate,
) -> Motoboy:
    """Atualiza nome, e-mail normalizado e idade garantindo unicidade do e-mail."""
    motoboy = buscar_motoboy_service(session=session, motoboy_id=motoboy_id)

    email = motoboy_update.email.strip().lower()
    nome = motoboy_update.nome.strip()

    existente = consultar_motoboy_email(session, email)
    if existente and existente.id != motoboy.id:
        raise HTTPException(
            status_code=409,
            detail="Já existe um motoboy cadastrado com este e-mail.",
        )

    dados_normalizados = motoboy_update.model_copy(
        update={"email": email, "nome": nome}
    )

    try:
        return atualizar_objeto(
            session=session,
            objeto=motoboy,
            dados=dados_normalizados,
            campos_permitidos={"nome", "email", "idade"},
        )
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Já existe um motoboy cadastrado com este e-mail.",
        ) from exc


def atualizar_senha_motoboy_service(
    session: Session,
    motoboy_id: int,
    motoboy_update: MotoboyPassUpdate,
) -> Motoboy:
    """Troca a senha e incrementa `token_version` para revogar tokens anteriores."""
    motoboy = buscar_motoboy_service(session=session, motoboy_id=motoboy_id)

    if not verificar_senha(senha=motoboy_update.senha_atual, hash=motoboy.senha):
        raise HTTPException(
            status_code=401,
            detail="Senha atual inválida",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if motoboy_update.senha_atual == motoboy_update.senha_nova:
        raise HTTPException(
            status_code=400,
            detail="A nova senha não pode ser igual à anterior",
        )

    motoboy.senha = gerar_hash(motoboy_update.senha_nova)
    motoboy.token_version = (motoboy.token_version or 0) + 1

    try:
        session.commit()
        session.refresh(motoboy)
    except Exception:
        session.rollback()
        raise

    return motoboy
