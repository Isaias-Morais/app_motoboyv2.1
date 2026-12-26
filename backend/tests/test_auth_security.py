import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import bcrypt
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.models.motoboy_model import Motoboy
from backend.app.security.jwt import ALGORITHM, JWT_AUDIENCE, JWT_ISSUER, SECRET_KEY
from backend.tests.conftest import criar_usuario_e_headers

REPO_ROOT = Path(__file__).resolve().parents[2]


def _assinar_token_custom(payload: dict) -> str:
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def _payload_valido(user_id: int, tv: int = 0) -> dict:
    agora = datetime.now(UTC)
    return {
        "sub": str(user_id),
        "tv": tv,
        "iat": agora,
        "nbf": agora,
        "exp": agora + timedelta(minutes=15),
        "jti": str(uuid4()),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
    }


def test_cadastro_normalizacao_login_me_e_duplicidade(client: TestClient, db_session: Session):
    resp_create = client.post(
        "/Motoboy/create",
        json={
            "nome": "  Carlos Silva  ",
            "email": "  Carlos.Silva@Exemplo.COM  ",
            "senha": "SenhaForte123",
            "idade": 25,
        },
    )
    assert resp_create.status_code == 200
    body = resp_create.json()
    assert body["nome"] == "Carlos Silva"
    assert body["email"] == "carlos.silva@exemplo.com"
    assert body["idade"] == 25

    usuario_db = db_session.query(Motoboy).filter(Motoboy.id == body["id"]).one()
    assert usuario_db.senha.startswith("$argon2")
    assert usuario_db.token_version == 0

    resp_dup = client.post(
        "/Motoboy/create",
        json={
            "nome": "Outro Nome",
            "email": "CARLOS.SILVA@exemplo.com",
            "senha": "OutraSenha123",
            "idade": 30,
        },
    )
    assert resp_dup.status_code == 409

    resp_login = client.post(
        "/Motoboy/auth",
        data={"username": "  CARLOS.SILVA@EXEMPLO.COM ", "password": "SenhaForte123"},
    )
    assert resp_login.status_code == 200
    token = resp_login.json()["access_token"]
    assert resp_login.json()["token_type"] == "bearer"

    resp_me = client.get("/Motoboy/me", headers={"Authorization": f"Bearer {token}"})
    assert resp_me.status_code == 200
    assert resp_me.json()["email"] == "carlos.silva@exemplo.com"


def test_atualizar_dados_motoboy_e_conflito_email(client: TestClient):
    _, headers_a, _ = criar_usuario_e_headers(client, email="a@teste.com")
    _, _, _ = criar_usuario_e_headers(client, email="b@teste.com")

    resp_ok = client.patch(
        "/Motoboy/atualizar",
        headers=headers_a,
        json={"nome": "  Nome Novo  ", "email": "  A.NOVO@TESTE.COM ", "idade": 31},
    )
    assert resp_ok.status_code == 200
    assert resp_ok.json()["nome"] == "Nome Novo"
    assert resp_ok.json()["email"] == "a.novo@teste.com"
    assert resp_ok.json()["idade"] == 31

    resp_conflito = client.patch(
        "/Motoboy/atualizar",
        headers=headers_a,
        json={"nome": "Nome Novo", "email": "B@TESTE.COM", "idade": 31},
    )
    assert resp_conflito.status_code == 409


def test_troca_senha_sucesso_erros_e_revogacao_jwt(client: TestClient, db_session: Session):
    usuario, headers_antigo, token_antigo = criar_usuario_e_headers(
        client,
        email="revogacao@teste.com",
        senha="SenhaInicial123",
    )

    resp_errada = client.patch(
        "/Motoboy/atualizar_senha",
        headers=headers_antigo,
        json={"senha_atual": "SenhaErrada123", "senha_nova": "SenhaNova456"},
    )
    assert resp_errada.status_code == 401
    assert resp_errada.headers.get("www-authenticate") == "Bearer"

    resp_igual = client.patch(
        "/Motoboy/atualizar_senha",
        headers=headers_antigo,
        json={"senha_atual": "SenhaInicial123", "senha_nova": "SenhaInicial123"},
    )
    assert resp_igual.status_code == 400

    resp_ok = client.patch(
        "/Motoboy/atualizar_senha",
        headers=headers_antigo,
        json={"senha_atual": "SenhaInicial123", "senha_nova": "SenhaNova456"},
    )
    assert resp_ok.status_code == 200

    resp_token_revogado = client.get(
        "/Motoboy/me",
        headers={"Authorization": f"Bearer {token_antigo}"},
    )
    assert resp_token_revogado.status_code == 401
    assert resp_token_revogado.headers.get("www-authenticate") == "Bearer"

    resp_novo_login = client.post(
        "/Motoboy/auth",
        data={"username": "revogacao@teste.com", "password": "SenhaNova456"},
    )
    assert resp_novo_login.status_code == 200
    novo_token = resp_novo_login.json()["access_token"]
    payload = jwt.decode(
        novo_token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
    )
    assert payload["tv"] == 1

    db_session.expire_all()
    usuario_db = db_session.query(Motoboy).filter(Motoboy.id == usuario["id"]).one()
    assert usuario_db.token_version == 1
    assert usuario_db.senha.startswith("$argon2")

    resp_me_novo = client.get(
        "/Motoboy/me",
        headers={"Authorization": f"Bearer {novo_token}"},
    )
    assert resp_me_novo.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {"nome": "Teste", "email": "p1@teste.com", "senha": "1234567", "idade": 20},
        {"nome": "Teste", "email": "p2@teste.com", "senha": "é" * 37, "idade": 20},
        {"nome": "Teste", "email": "p3@teste.com", "senha": "SenhaValida123", "idade": 17},
        {"nome": "   ", "email": "p4@teste.com", "senha": "SenhaValida123", "idade": 20},
    ],
)
def test_politica_cadastro_senha_idade_nome(client: TestClient, payload: dict):
    resp = client.post("/Motoboy/create", json=payload)
    assert resp.status_code == 422


def test_bcrypt_legado_rehash_transparente_e_senha_longa_sem_500(
    client: TestClient,
    db_session: Session,
):
    hash_bcrypt = bcrypt.hashpw(b"SenhaLegada123", bcrypt.gensalt()).decode("utf-8")
    assert hash_bcrypt.startswith("$2b$")

    usuario = Motoboy(
        nome="Legado Bcrypt",
        idade=30,
        email="legado@teste.com",
        senha=hash_bcrypt,
        token_version=0,
    )
    db_session.add(usuario)
    db_session.commit()
    db_session.refresh(usuario)

    resp_longa = client.post(
        "/Motoboy/auth",
        data={"username": "legado@teste.com", "password": "é" * 40},
    )
    assert resp_longa.status_code == 401
    assert resp_longa.headers.get("www-authenticate") == "Bearer"

    resp_login = client.post(
        "/Motoboy/auth",
        data={"username": "legado@teste.com", "password": "SenhaLegada123"},
    )
    assert resp_login.status_code == 200
    assert resp_login.json()["access_token"]

    db_session.expire_all()
    usuario_atualizado = db_session.query(Motoboy).filter(Motoboy.id == usuario.id).one()
    assert usuario_atualizado.senha.startswith("$argon2")


def test_login_invalido_usuario_existente_e_inexistente_retorna_401_www_authenticate(
    client: TestClient,
):
    criar_usuario_e_headers(client, email="existe@teste.com", senha="SenhaCorreta123")

    resp_existente = client.post(
        "/Motoboy/auth",
        data={"username": "existe@teste.com", "password": "SenhaIncorreta123"},
    )
    assert resp_existente.status_code == 401
    assert resp_existente.headers.get("www-authenticate") == "Bearer"

    resp_inexistente = client.post(
        "/Motoboy/auth",
        data={"username": "naoexiste@teste.com", "password": "QualquerSenha123"},
    )
    assert resp_inexistente.status_code == 401
    assert resp_inexistente.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("claim_ausente", ["iss", "aud", "jti", "nbf", "iat", "sub", "exp"])
def test_token_sem_claim_obrigatoria_rejeitado(client: TestClient, claim_ausente: str):
    usuario, _, _ = criar_usuario_e_headers(client, email=f"claim-{claim_ausente}@teste.com")
    payload = _payload_valido(usuario["id"])
    payload.pop(claim_ausente)
    token = _assinar_token_custom(payload)

    resp = client.get("/Motoboy/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("tv_invalido", [None, True, False, 0.0, 1.5, "invalido"])
def test_token_com_tv_invalido_rejeitado(client: TestClient, tv_invalido):
    usuario, _, _ = criar_usuario_e_headers(client, email="tv@teste.com")
    payload = _payload_valido(usuario["id"])
    if tv_invalido is None:
        payload.pop("tv")
    else:
        payload["tv"] = tv_invalido
    token = _assinar_token_custom(payload)

    resp = client.get("/Motoboy/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate") == "Bearer"


def test_token_malformado_e_expirado_rejeitados(client: TestClient):
    usuario, _, _ = criar_usuario_e_headers(client, email="expirado@teste.com")

    resp_malformado = client.get(
        "/Motoboy/me",
        headers={"Authorization": "Bearer token.malformado.aqui"},
    )
    assert resp_malformado.status_code == 401
    assert resp_malformado.headers.get("www-authenticate") == "Bearer"

    payload_expirado = _payload_valido(usuario["id"])
    payload_expirado["exp"] = datetime.now(UTC) - timedelta(minutes=5)
    payload_expirado["iat"] = datetime.now(UTC) - timedelta(minutes=10)
    payload_expirado["nbf"] = datetime.now(UTC) - timedelta(minutes=10)
    token_expirado = _assinar_token_custom(payload_expirado)

    resp_expirado = client.get(
        "/Motoboy/me",
        headers={"Authorization": f"Bearer {token_expirado}"},
    )
    assert resp_expirado.status_code == 401
    assert resp_expirado.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize(
    ("secret_key", "access_token_time"),
    [
        ("curta-demais", "30"),
        ("   ", "30"),
        ("changeme-123456789012345678901234567890", "30"),
        ("sua_chave_muito_longa_123456789012345678", "30"),
        ("chave-valida-isolada-com-mais-de-32-bytes-ok", "0"),
        ("chave-valida-isolada-com-mais-de-32-bytes-ok", "-10"),
        ("chave-valida-isolada-com-mais-de-32-bytes-ok", "abc"),
    ],
)
def test_validacao_secret_key_e_access_token_time_em_subprocesso(
    tmp_path: Path,
    secret_key: str,
    access_token_time: str,
):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["DATABASE_URL"] = "sqlite:///:memory:"
    env["SECRET_KEY"] = secret_key
    env["ACCESS_TOKEN_TIME"] = access_token_time

    resultado = subprocess.run(
        [sys.executable, "-c", "import backend.app.security.jwt"],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert resultado.returncode != 0
    assert "RuntimeError" in resultado.stderr
