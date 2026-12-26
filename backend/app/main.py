"""Ponto de entrada da API FastAPI, middlewares, healthchecks e handlers globais."""

import logging
import re
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.config import carregar_settings
from backend.app.core.logging import configurar_logging, request_id_ctx
from backend.app.database.db import get_db
from backend.app.routers.abastecimento_router import router as router_abastecimento
from backend.app.routers.dashboard_periodo_router import (
    router as router_dashboard_periodo,
)
from backend.app.routers.dashboard_router import router as router_dashboard
from backend.app.routers.dia_de_trabalho_router import router as router_dia_de_trabalho
from backend.app.routers.manuntecao_router import router as router_manuntecao
from backend.app.routers.moto_router import router as router_moto
from backend.app.routers.motoboy_router import router as router_motoboy
from backend.app.security.rate_limit import limiter

settings = carregar_settings()
configurar_logging(settings.log_level)
logger = logging.getLogger("app_motoboy")

ENV = settings.app_env
IS_PRODUCTION = settings.is_production
IS_DEV = settings.is_dev

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

PREFIXOS_ROTAS_AUTENTICADAS = (
    "/Motoboy/me",
    "/Motoboy/ativa",
    "/Motoboy/busca",
    "/Motoboy/atualizar",
    "/moto/",
    "/abastecimento/",
    "/manutencao/",
    "/dia_de_trabalhada/",
    "/dashboard/",
)


def _obter_ou_gerar_request_id(request: Request) -> str:
    atual = request_id_ctx.get()
    if atual and atual != "-":
        return atual
    recebido = (request.headers.get("x-request-id") or "").strip()
    if recebido and _REQUEST_ID_RE.match(recebido):
        return recebido
    return uuid4().hex


def _montar_headers_seguranca(request: Request) -> dict[str, str]:
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "X-Request-ID": _obter_ou_gerar_request_id(request),
    }
    if request.headers.get("authorization") or request.url.path.startswith(
        PREFIXOS_ROTAS_AUTENTICADAS
    ):
        headers["Cache-Control"] = "no-store"
        headers["Pragma"] = "no-cache"
    return headers


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Gerencia logs de ciclo de vida sem executar `create_all` no startup."""
    logger.info("Iniciando App Motoboy V2 (env=%s)", ENV)
    yield
    logger.info("Encerrando App Motoboy V2")


app = FastAPI(
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origens_cors,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$" if IS_DEV else None,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.middleware("http")
async def adicionar_headers_e_log_requisicao(request: Request, call_next):
    """Propaga `X-Request-ID`, aplica headers de segurança e registra log JSON."""
    request_id = _obter_ou_gerar_request_id(request)
    token_ctx = request_id_ctx.set(request_id)
    inicio = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        for header, valor in _montar_headers_seguranca(request).items():
            response.headers[header] = valor
        return response
    finally:
        duracao_ms = round((time.perf_counter() - inicio) * 1000, 2)
        logger.info(
            "Requisição concluída",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": status_code,
                "duration_ms": duracao_ms,
            },
        )
        request_id_ctx.reset(token_ctx)


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    """Trata erros de banco retornando 500 sanitizado com headers de segurança."""
    logger.exception("Erro ao acessar o banco de dados", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno ao acessar o banco de dados."},
        headers=_montar_headers_seguranca(request),
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """Trata exceções não mapeadas retornando 500 sanitizado."""
    logger.exception("Erro interno não tratado", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno do servidor."},
        headers=_montar_headers_seguranca(request),
    )


@app.get("/")
def home():
    """Retorna informações básicas da API."""
    return {
        "status": "online",
        "api": "App Motoboy V2",
        "version": "1.0.0",
    }


@app.get("/health", tags=["health"])
def healthcheck():
    """Endpoint de liveness indicando que o processo da API está ativo."""
    return {"status": "ok"}


@app.get("/ready", tags=["health"])
def readiness_check(request: Request, db: Session = Depends(get_db)):
    """Endpoint de readiness validando conectividade com o banco via `SELECT 1`."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Falha no readiness check do banco de dados")
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "detail": "Banco de dados indisponível."},
            headers=_montar_headers_seguranca(request),
        )
    return {"status": "ready"}


app.include_router(router_motoboy)
app.include_router(router_moto)
app.include_router(router_abastecimento)
app.include_router(router_manuntecao)
app.include_router(router_dia_de_trabalho)
app.include_router(router_dashboard)
app.include_router(router_dashboard_periodo)
