"""Logging estructurado y parseable por máquina.

Cada registro es un objeto JSON con timestamp, nivel, logger, mensaje y los
campos adicionales que se pasen mediante ``extra={...}``, de modo que las
salidas de inferencia puedan agregarse con cualquier herramienta de logs.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

#: Atributos estándar de ``LogRecord`` que no forman parte del payload.
_RESERVED = set(
    logging.LogRecord("", 0, "", 0, "", (), None).__dict__
) | {
    "message",
    "asctime",
    "args",
    "exc_text",
    "exc_info",
    "stack_info",
    "taskName",
}


class JsonFormatter(logging.Formatter):
    """Convierte cada registro en una línea JSON autocontenida."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def get_logger(name: str = "acciguard", level: int = logging.INFO) -> logging.Logger:
    """Devuelve un logger con un único handler en formato JSON."""
    logger = logging.getLogger(name)
    if not any(isinstance(handler.formatter, JsonFormatter) for handler in logger.handlers):
        handler = logging.StreamHandler(stream=sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(level)
        logger.propagate = False
    return logger
