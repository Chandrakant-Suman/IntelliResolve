import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from uuid import uuid4

correlation = ContextVar("correlation", default="")
logger = logging.getLogger("intelliresolve")
logger.propagate = False


def configure(level: str, hosted: bool):
    for old in logger.handlers[:]:
        logger.removeHandler(old)
        old.close()
    if hosted:
        handler = logging.StreamHandler(sys.stdout)
    else:
        Path("logs").mkdir(exist_ok=True)
        handler = RotatingFileHandler(
            "logs/application.jsonl", maxBytes=1000000, backupCount=3, encoding="utf8"
        )
    logger.addHandler(handler)
    logger.setLevel(level)


def event(name: str, level: int = logging.INFO, **fields):
    safe = {
        k: v
        for k, v in fields.items()
        if k
        in {
            "status",
            "latency_ms",
            "tokens",
            "attempt",
            "provider",
            "request_id",
            "conversation_id",
            "tool",
            "workflow_id",
        }
    }
    logger.log(
        level,
        json.dumps(
            dict(
                timestamp=datetime.now(UTC).isoformat(),
                event_id=uuid4().hex,
                correlation_id=correlation.get(),
                event=name,
                level=logging.getLevelName(level),
                **safe,
            )
        ),
    )
