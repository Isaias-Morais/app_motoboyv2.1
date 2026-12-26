"""Testes de infraestrutura, observabilidade, constraints e Alembic (Fase 5)."""

import os
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.database.engine import create_app_engine
from backend.app.main import app
from backend.app.models.abastecimento_model import Abastecimento
from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
from backend.app.models.moto_model import Moto
from backend.app.models.motoboy_model import Motoboy

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_health_ready_e_request_id(client: TestClient):
    resp_health = client.get("/health")
    assert resp_health.status_code == 200
    assert resp_health.json() == {"status": "ok"}
    assert resp_health.headers.get("x-request-id")
    assert resp_health.headers.get("x-content-type-options") == "nosniff"

    resp_echo = client.get("/health", headers={"X-Request-ID": "req-teste-123"})
    assert resp_echo.status_code == 200
    assert resp_echo.headers.get("x-request-id") == "req-teste-123"

    resp_invalido = client.get("/health", headers={"X-Request-ID": "invalido com espaco"})
    assert resp_invalido.status_code == 200
    assert resp_invalido.headers.get("x-request-id") != "invalido com espaco"

    resp_ready = client.get("/ready")
    assert resp_ready.status_code == 200
    assert resp_ready.json() == {"status": "ready"}


def test_ready_retorna_503_quando_banco_indisponivel(client: TestClient):
    class _SessaoQuebrada:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT 1", {}, Exception("db down"))

    def _override_quebrado():
        yield _SessaoQuebrada()

    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = _override_quebrado
    try:
        resp = client.get("/ready")
    finally:
        if previous is not None:
            app.dependency_overrides[get_db] = previous
        else:
            app.dependency_overrides.pop(get_db, None)

    assert resp.status_code == 503
    assert resp.json()["status"] == "unavailable"
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("x-request-id")


def test_motoboy_repr_nao_expoe_pii():
    motoboy = Motoboy(
        id=7,
        nome="Maria Secreta",
        idade=29,
        email="maria.secreta@exemplo.com",
        senha="hash-ficticio-teste",
    )
    texto = repr(motoboy)
    assert texto == "<Motoboy id=7>"
    assert "maria.secreta@exemplo.com" not in texto
    assert "Maria Secreta" not in texto
    assert "29" not in texto


def test_engine_valida_database_url_e_ssl_em_producao():
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app_engine("")

    with pytest.raises(RuntimeError, match="sslmode=require"):
        create_app_engine(
            "postgresql+psycopg://usuario:senha@db.exemplo.com:5432/app_motoboy",
            is_production=True,
        )

    engine_ssl = create_app_engine(
        "postgresql+psycopg://usuario:senha@db.exemplo.com:5432/app_motoboy?sslmode=require",
        is_production=True,
    )
    engine_ssl.dispose()


def test_constraints_e_default_tanque_completo(db_session: Session):
    motoboy = Motoboy(
        nome="Joao Teste",
        idade=25,
        email="joao.constraints@teste.com",
        senha="hash-ficticio-teste",
    )
    db_session.add(motoboy)
    db_session.commit()
    db_session.refresh(motoboy)

    moto = Moto(
        marca="Honda",
        modelo="CG 160",
        ano=2024,
        quilometragem=1000,
        consumo=35.0,
        motoboy_id=motoboy.id,
    )
    db_session.add(moto)
    db_session.commit()
    db_session.refresh(moto)

    motoboy.moto_ativa = moto.id
    db_session.commit()

    abast = Abastecimento(
        data_abastecimento=date(2026, 12, 1),
        posto="Posto Central",
        litros=5.0,
        valor=Decimal("30.00"),
        quilometragem_abastecimento=1050,
        moto_id=moto.id,
    )
    db_session.add(abast)
    db_session.commit()
    db_session.refresh(abast)
    assert abast.tanque_completo is False

    abast_dup = Abastecimento(
        data_abastecimento=date(2026, 12, 2),
        posto="Posto Sul",
        litros=4.0,
        valor=Decimal("24.00"),
        quilometragem_abastecimento=1050,
        moto_id=moto.id,
    )
    db_session.add(abast_dup)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    dia_invalido = Dia_de_trabalho(
        data_trabalhada=date(2026, 12, 3),
        quilometragem_inicial=2000,
        quilometragem_final=1900,
        ganho_bruto=Decimal("100.00"),
        moto_id=moto.id,
    )
    db_session.add(dia_invalido)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.execute(text("DELETE FROM motos WHERE id = :id"), {"id": moto.id})
    db_session.commit()
    db_session.expire_all()
    motoboy_atualizado = db_session.query(Motoboy).filter(Motoboy.id == motoboy.id).one()
    assert motoboy_atualizado.moto_ativa is None


def test_alembic_upgrade_downgrade_sqlite_e_sql_postgres(tmp_path: Path):
    db_file = tmp_path / "alembic_test.sqlite3"
    sqlite_url = f"sqlite:///{db_file.as_posix()}"

    env = os.environ.copy()
    env["DATABASE_URL"] = sqlite_url
    env["SECRET_KEY"] = "chave-teste-alembic-com-mais-de-32-bytes-ok-12345"

    for args in (
        ["upgrade", "head"],
        ["downgrade", "-1"],
        ["upgrade", "head"],
    ):
        res = subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"alembic {args} falhou:\n{res.stderr}"

    engine = create_app_engine(sqlite_url)
    try:
        tabelas = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()

    assert {
        "motoboys",
        "motos",
        "abastecimentos",
        "manutencao",
        "dia_de_trabalho",
        "alembic_version",
    }.issubset(tabelas)

    env_pg = env.copy()
    env_pg["DATABASE_URL"] = "postgresql+psycopg://user:pass@127.0.0.1:5432/app_motoboy"
    res_sql = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=str(REPO_ROOT),
        env=env_pg,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_sql.returncode == 0, res_sql.stderr
    assert "CREATE TABLE motoboys" in res_sql.stdout
    assert "fk_motoboys_moto_ativa_motos" in res_sql.stdout
    assert "uq_abastecimento_moto_km" in res_sql.stdout
