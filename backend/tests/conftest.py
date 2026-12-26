import os
from collections.abc import Generator

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "chave-teste-isolada-pytest-fase4-com-mais-de-32-bytes"
os.environ["ACCESS_TOKEN_TIME"] = "30"
os.environ["ENV"] = "development"
os.environ["ENVIRONMENT"] = "development"
os.environ["JWT_ISSUER"] = "app-motoboy-api"
os.environ["JWT_AUDIENCE"] = "app-motoboy-client"
os.environ["RATE_LIMIT_AUTH"] = "10/minute"
os.environ["RATE_LIMIT_CREATE"] = "5/minute"
os.environ["CORS_ALLOWED_ORIGINS"] = "http://127.0.0.1:4173,http://localhost:4173"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database.base import Base
from backend.app.database.db import get_db
from backend.app.main import app
from backend.app.models.abastecimento_model import Abastecimento  # noqa: F401
from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho  # noqa: F401
from backend.app.models.manutencao_model import Manutencao  # noqa: F401
from backend.app.models.moto_model import Moto  # noqa: F401
from backend.app.models.motoboy_model import Motoboy  # noqa: F401
from backend.app.security.rate_limit import limiter

TEST_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(TEST_ENGINE, "connect")
def _habilitar_foreign_keys_sqlite(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=TEST_ENGINE,
)


@pytest.fixture(autouse=True)
def resetar_rate_limiter() -> Generator[None, None, None]:
    limiter._storage.reset()
    yield
    limiter._storage.reset()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    with TEST_ENGINE.begin() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        Base.metadata.drop_all(bind=conn)
        Base.metadata.create_all(bind=conn)
        conn.execute(text("PRAGMA foreign_keys=ON"))
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        with TEST_ENGINE.begin() as conn:
            conn.execute(text("PRAGMA foreign_keys=OFF"))
            Base.metadata.drop_all(bind=conn)
            conn.execute(text("PRAGMA foreign_keys=ON"))


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def criar_usuario_e_headers(
    client: TestClient,
    *,
    nome: str = "Motoboy Teste",
    email: str = "motoboy@teste.com",
    senha: str = "SenhaSegura123",
    idade: int = 28,
) -> tuple[dict, dict[str, str], str]:
    limiter._storage.reset()
    resp_create = client.post(
        "/Motoboy/create",
        json={"nome": nome, "email": email, "senha": senha, "idade": idade},
    )
    assert resp_create.status_code == 200, resp_create.text

    resp_login = client.post(
        "/Motoboy/auth",
        data={"username": email, "password": senha},
    )
    assert resp_login.status_code == 200, resp_login.text
    token = resp_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    return resp_create.json(), headers, token


def criar_moto(
    client: TestClient,
    headers: dict[str, str],
    *,
    marca: str = "Honda",
    modelo: str = "CG 160",
    ano: int = 2024,
    quilometragem: int = 10000,
    consumo: float = 35.0,
) -> dict:
    resp = client.post(
        "/moto/create",
        headers=headers,
        json={
            "marca": marca,
            "modelo": modelo,
            "ano": ano,
            "quilometragem": quilometragem,
            "consumo": consumo,
        },
    )
    assert resp.status_code == 200, resp.text
    return resp.json()
