"""Configurações da aplicação carregadas de variáveis de ambiente."""

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Parâmetros de runtime, segurança, banco e observabilidade da API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = ""
    secret_key: str = ""
    access_token_time: int = 30
    jwt_issuer: str = "app-motoboy-api"
    jwt_audience: str = "app-motoboy-client"

    env: str = ""
    environment: str = "development"
    cors_allowed_origins: str = "http://127.0.0.1:4173,http://localhost:4173"

    rate_limit_auth: str = "10/minute"
    rate_limit_create: str = "5/minute"

    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_recycle: int = 1800
    db_connect_timeout: int = 10

    log_level: str = "INFO"

    @property
    def app_env(self) -> str:
        """Retorna o nome normalizado do ambiente de execução."""
        return (self.env or self.environment or "development").strip().lower()

    @property
    def is_production(self) -> bool:
        """Indica se a aplicação está em ambiente de produção."""
        return self.app_env in {"production", "prod"}

    @property
    def is_dev(self) -> bool:
        """Indica se a aplicação está em ambiente de desenvolvimento local."""
        return self.app_env in {"dev", "development", "local"}

    @property
    def origens_cors(self) -> list[str]:
        """Retorna a lista de origens CORS permitidas."""
        return [
            origem.strip()
            for origem in self.cors_allowed_origins.split(",")
            if origem.strip()
        ]


def carregar_settings() -> Settings:
    """Carrega e valida as configurações, convertendo erros em `RuntimeError`."""
    try:
        return Settings()
    except ValidationError as exc:
        raise RuntimeError(
            f"Configuração de ambiente inválida: {exc.errors()[0].get('loc', ())}"
        ) from exc
