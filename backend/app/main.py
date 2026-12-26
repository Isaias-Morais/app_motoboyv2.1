import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database.base import Base
from backend.app.database.engine import engine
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

load_dotenv()

ENV = os.getenv("ENV", os.getenv("ENVIRONMENT", "development")).strip().lower()
IS_PRODUCTION = ENV in {"production", "prod"}
IS_DEV = ENV in {"dev", "development", "local"}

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


def _montar_headers_seguranca(request: Request) -> dict[str, str]:
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    }
    if request.headers.get("authorization") or request.url.path.startswith(PREFIXOS_ROTAS_AUTENTICADAS):
        headers["Cache-Control"] = "no-store"
        headers["Pragma"] = "no-cache"
    return headers


app = FastAPI(
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

origens_permitidas = [
    origem.strip()
    for origem in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://127.0.0.1:4173,http://localhost:4173",
    ).split(",")
    if origem.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origens_permitidas,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$" if IS_DEV else None,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.middleware("http")
async def adicionar_headers_seguranca(request: Request, call_next):
    response = await call_next(request)
    for header, valor in _montar_headers_seguranca(request).items():
        response.headers[header] = valor
    return response


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno ao acessar o banco de dados."},
        headers=_montar_headers_seguranca(request),
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno do servidor."},
        headers=_montar_headers_seguranca(request),
    )


@app.get("/")
def home():
    return {
        "status": "online",
        "api": "App Motoboy V2",
        "version": "1.0.0"
    }


@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)


app.include_router(router_motoboy)
app.include_router(router_moto)
app.include_router(router_abastecimento)
app.include_router(router_manuntecao)
app.include_router(router_dia_de_trabalho)
app.include_router(router_dashboard)
app.include_router(router_dashboard_periodo)
