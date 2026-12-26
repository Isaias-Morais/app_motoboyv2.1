"""Logging estruturado em JSON com correlação por `request_id`."""

import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

_CAMPOS_EXTRAS_SEGUROS = ("method", "path", "status_code", "duration_ms")


class JsonFormatter(logging.Formatter):
    """Formata registros de log em JSON compacto sem expor dados sensíveis."""

    def format(self, record: logging.LogRecord) -> str:
        """Serializa o `LogRecord` para uma linha JSON estruturada."""
        payload: dict[str, object] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_ctx.get(),
        }
        for campo in _CAMPOS_EXTRAS_SEGUROS:
            valor = getattr(record, campo, None)
            if valor is not None:
                payload[campo] = valor
        if record.exc_info:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else "Exception"
            payload["traceback"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configurar_logging(level: str = "INFO") -> None:
    """Configura o logger raiz de forma idempotente para saída JSON."""
    nivel = getattr(logging, (level or "INFO").strip().upper(), logging.INFO)
    root = logging.getLogger()
    root.setLevel(nivel)

    if any(isinstance(handler.formatter, JsonFormatter) for handler in root.handlers):
        return

    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root.handlers = [handler]
