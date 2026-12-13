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


# Events copied to a focused stream in addition to application.jsonl.
CATEGORIES = {
    "audit": {"login", "transition", "approval"},
    "tools": {
        "sandbox_read",
        "patch_validation",
        "semantic_retrieval",
        "lexical_fallback",
        "sandbox_sync_failed",
        "sandbox_revision_changed",
        "sandbox_publication_started",
        "sandbox_publication_completed",
    },
    "agent": {"classification", "provider_"},
}


def _only(category: str):
    def check(record: logging.LogRecord) -> bool:
        if category == "errors":
            return record.levelno >= logging.ERROR
        name = getattr(record, "event_name", "")
        return any(
            name == item or (item.endswith("_") and name.startswith(item))
            for item in CATEGORIES[category]
        )

    return check


def configure(level: str, hosted: bool, directory: str | Path = "logs"):
    for old in logger.handlers[:]:
        logger.removeHandler(old)
        old.close()
    if hosted:
        logger.addHandler(logging.StreamHandler(sys.stdout))
    else:
        Path(directory).mkdir(exist_ok=True)
        for name in ("application", "errors", *CATEGORIES):
            handler = RotatingFileHandler(
                Path(directory) / f"{name}.jsonl",
                maxBytes=1000000,
                backupCount=3,
                encoding="utf8",
            )
            if name != "application":
                handler.addFilter(_only(name))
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
        extra={"event_name": name},
    )
