"""Ambiente de execução de migrações do Alembic."""

import os
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

from backend.app.database.base import Base
from backend.app.models.abastecimento_model import Abastecimento  # noqa: F401
from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho  # noqa: F401
from backend.app.models.manutencao_model import Manutencao  # noqa: F401
from backend.app.models.moto_model import Moto  # noqa: F401
from backend.app.models.motoboy_model import Motoboy  # noqa: F401

load_dotenv()

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _obter_database_url() -> str:
    url = (os.getenv("DATABASE_URL") or config.get_main_option("sqlalchemy.url") or "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL deve ser definida para executar migrações Alembic.")
    return url


def run_migrations_offline() -> None:
    """Executa migrações em modo offline gerando SQL sem conexão ativa."""
    url = _obter_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=url.startswith("sqlite"),
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Executa migrações em modo online com conexão ativa ao banco."""
    url = _obter_database_url()
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=url.startswith("sqlite"),
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
