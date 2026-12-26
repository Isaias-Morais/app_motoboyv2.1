import os
import subprocess
import sys
from pathlib import Path

from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from backend.app.main import app
from backend.app.routers import moto_router
from backend.tests.conftest import criar_usuario_e_headers

REPO_ROOT = Path(__file__).resolve().parents[2]


def _assert_headers_seguranca_base(headers) -> None:
    assert headers.get("x-content-type-options") == "nosniff"
    assert headers.get("x-frame-options") == "DENY"
    assert (
        headers.get("strict-transport-security")
        == "max-age=31536000; includeSubDomains"
    )


def test_rate_limit_auth_retorna_429(client: TestClient):
    status_codes = [
        client.post(
            "/Motoboy/auth",
            data={"username": "rl-auth@teste.com", "password": "SenhaInvalida123"},
        ).status_code
        for _ in range(11)
    ]
    assert status_codes[:10] == [401] * 10
    assert status_codes[10] == 429


def test_rate_limit_create_retorna_429(client: TestClient):
    status_codes = [
        client.post(
            "/Motoboy/create",
            json={
                "nome": f"Usuario {i}",
                "email": f"rl-create-{i}@teste.com",
                "senha": "SenhaValida123",
                "idade": 25,
            },
        ).status_code
        for i in range(6)
    ]
    assert status_codes[:5] == [200] * 5
    assert status_codes[5] == 429


def test_headers_seguranca_em_rotas_publicas_autenticadas_e_erros(client: TestClient):
    resp_home = client.get("/")
    assert resp_home.status_code == 200
    _assert_headers_seguranca_base(resp_home.headers)
    assert "cache-control" not in resp_home.headers
    assert "pragma" not in resp_home.headers

    _, headers, _ = criar_usuario_e_headers(client, email="headers@teste.com")
    resp_me = client.get("/Motoboy/me", headers=headers)
    assert resp_me.status_code == 200
    _assert_headers_seguranca_base(resp_me.headers)
    assert resp_me.headers.get("cache-control") == "no-store"
    assert resp_me.headers.get("pragma") == "no-cache"

    resp_401 = client.get("/Motoboy/me")
    assert resp_401.status_code == 401
    _assert_headers_seguranca_base(resp_401.headers)
    assert resp_401.headers.get("cache-control") == "no-store"
    assert resp_401.headers.get("pragma") == "no-cache"

    resp_404 = client.get("/rota-inexistente")
    assert resp_404.status_code == 404
    _assert_headers_seguranca_base(resp_404.headers)


def test_cors_sem_put_em_allow_methods():
    cors_middleware = next(
        mw for mw in app.user_middleware if mw.cls is CORSMiddleware
    )
    allow_methods = cors_middleware.kwargs.get("allow_methods", [])
    assert "PUT" not in allow_methods
    assert {"GET", "POST", "PATCH", "DELETE", "OPTIONS"}.issubset(set(allow_methods))


def test_producao_desabilita_docs_openapi_e_cors_regex(tmp_path: Path):
    script = """
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from backend.app.main import app

cors = next(mw for mw in app.user_middleware if mw.cls is CORSMiddleware)
assert cors.kwargs.get("allow_origin_regex") is None
assert "PUT" not in cors.kwargs.get("allow_methods", [])

with TestClient(app) as client:
    for path in ("/docs", "/redoc", "/openapi.json"):
        resp = client.get(path)
        assert resp.status_code == 404, (path, resp.status_code)

    preflight_local = client.options(
        "/",
        headers={
            "Origin": "http://localhost:9999",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in preflight_local.headers

    preflight_prod = client.options(
        "/",
        headers={
            "Origin": "https://app.motoboy.prod.br",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight_prod.headers.get("access-control-allow-origin") == "https://app.motoboy.prod.br"
"""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["DATABASE_URL"] = "sqlite:///:memory:"
    env["SECRET_KEY"] = "chave-producao-teste-isolada-com-mais-de-32-bytes-ok"
    env["ACCESS_TOKEN_TIME"] = "30"
    env["ENV"] = "production"
    env["CORS_ALLOWED_ORIGINS"] = "https://app.motoboy.prod.br"

    resultado = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert resultado.returncode == 0, resultado.stderr


def test_handlers_globais_500_sqlalchemy_e_exception_sanitizados(
    client: TestClient,
    monkeypatch,
):
    _, headers, _ = criar_usuario_e_headers(client, email="erro500@teste.com")

    def _falhar_sqlalchemy(*args, **kwargs):
        raise OperationalError("SELECT segredo", {}, Exception("senha_banco_vazamento"))

    def _falhar_generico(*args, **kwargs):
        raise RuntimeError("detalhe_interno_sigiloso_stacktrace")

    with TestClient(app, raise_server_exceptions=False) as client_sem_raise:
        monkeypatch.setattr(moto_router, "busca_motos_motoboy_service", _falhar_sqlalchemy)
        resp_sql = client_sem_raise.get("/moto/motos", headers=headers)
        assert resp_sql.status_code == 500
        assert resp_sql.json() == {"detail": "Erro interno ao acessar o banco de dados."}
        assert "senha_banco_vazamento" not in resp_sql.text
        assert "Traceback" not in resp_sql.text
        _assert_headers_seguranca_base(resp_sql.headers)
        assert resp_sql.headers.get("cache-control") == "no-store"
        assert resp_sql.headers.get("pragma") == "no-cache"

        monkeypatch.setattr(moto_router, "busca_motos_motoboy_service", _falhar_generico)
        resp_exc = client_sem_raise.get("/moto/motos", headers=headers)
        assert resp_exc.status_code == 500
        assert resp_exc.json() == {"detail": "Erro interno do servidor."}
        assert "detalhe_interno_sigiloso_stacktrace" not in resp_exc.text
        assert "Traceback" not in resp_exc.text
        _assert_headers_seguranca_base(resp_exc.headers)
        assert resp_exc.headers.get("cache-control") == "no-store"
        assert resp_exc.headers.get("pragma") == "no-cache"
