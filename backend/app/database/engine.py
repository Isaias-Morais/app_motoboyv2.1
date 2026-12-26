"""Criação e configuração fail-fast do engine SQLAlchemy."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url

from backend.app.core.config import carregar_settings

_SSL_MODES_EXIGIDOS = {"require", "verify-ca", "verify-full"}


def create_app_engine(
    database_url: str,
    *,
    is_production: bool = False,
    pool_size: int = 5,
    max_overflow: int = 10,
    pool_recycle: int = 1800,
    connect_timeout: int = 10,
) -> Engine:
    """Cria o engine SQLAlchemy validando URL, SSL em produção e pool de conexões."""
    url_str = (database_url or "").strip()
    if not url_str:
        raise RuntimeError("DATABASE_URL deve ser definida antes de iniciar a aplicação.")

    url = make_url(url_str)
    if url.drivername.startswith("sqlite"):
        return create_engine(
            url,
            pool_pre_ping=True,
            connect_args={"check_same_thread": False},
        )

    if is_production and url.drivername.startswith("postgresql"):
        sslmode = str(url.query.get("sslmode", "")).strip().lower()
        if sslmode not in _SSL_MODES_EXIGIDOS:
            raise RuntimeError(
                "Em produção, DATABASE_URL deve exigir SSL (sslmode=require)."
            )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_recycle=pool_recycle,
        connect_args={"connect_timeout": connect_timeout},
    )


_settings = carregar_settings()
engine = create_app_engine(
    _settings.database_url,
    is_production=_settings.is_production,
    pool_size=_settings.db_pool_size,
    max_overflow=_settings.db_max_overflow,
    pool_recycle=_settings.db_pool_recycle,
    connect_timeout=_settings.db_connect_timeout,
)
