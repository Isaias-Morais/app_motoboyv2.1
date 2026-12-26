"""Configuração do rate limiter HTTP baseado em SlowAPI."""

from slowapi import Limiter
from slowapi.util import get_remote_address

from backend.app.core.config import carregar_settings

_settings = carregar_settings()

limiter = Limiter(key_func=get_remote_address)
RATE_LIMIT_AUTH = _settings.rate_limit_auth
RATE_LIMIT_CREATE = _settings.rate_limit_create
