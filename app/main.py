import logging
from contextlib import asynccontextmanager
from time import monotonic
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import Settings
from app.events import configure, correlation, event
from app.store import Store


class Status(BaseModel):
    status: str
    request_id: str


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()

    @asynccontextmanager
    async def lifespan(api):
        configure(cfg.log_level, cfg.app_env != "development")
        api.state.store = Store(cfg)
        event("startup")
        try:
            yield
        finally:
            api.state.store.close()

    api = FastAPI(title="IntelliResolve", lifespan=lifespan)
    api.state.cfg = cfg

    @api.middleware("http")
    async def trace(request: Request, call_next):
        uid = uuid4().hex
        token = correlation.set(uid)
        start = monotonic()
        try:
            try:
                response = await call_next(request)
            except Exception:  # noqa: BLE001 - sanitize unexpected failures at API boundary
                event("request_failed", logging.ERROR, request_id=uid)
                response = JSONResponse(
                    {"status": "unavailable", "request_id": uid}, 503
                )
            response.headers["X-Request-ID"] = uid
            event(
                "request",
                request_id=uid,
                status=response.status_code,
                latency_ms=round(1000 * (monotonic() - start)),
            )
            return response
        finally:
            correlation.reset(token)

    @api.get("/health")
    def health() -> Status:
        return Status(status="ok", request_id=correlation.get())

    @api.get("/ready")
    def ready() -> Status:
        if not api.state.store.ready():
            raise RuntimeError()
        return Status(status="ready", request_id=correlation.get())

    return api


app = create_app()
