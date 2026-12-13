import logging
import os
from contextlib import asynccontextmanager
from time import monotonic
from uuid import uuid4

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api import router
from app.config import Settings
from app.events import configure, correlation, event
from app.github import sync_publications
from app.knowledge import publish
from app.ownership import reminders
from app.store import Store


class Status(BaseModel):
    status: str
    request_id: str
    revision: str = os.getenv("RENDER_GIT_COMMIT", "local")


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()

    @asynccontextmanager
    async def lifespan(api):
        configure(cfg.log_level, cfg.app_env != "development")
        api.state.store = Store(cfg)
        if not api.state.store.find("knowledge", parent="shared"):
            publish(
                api.state.store,
                "Synthetic dialer manual",
                "Customer calls stop at 19:00 local time. Verify current configuration.",
            )
            publish(
                api.state.store,
                "Synthetic ledger manual",
                "Collection totals count each paid transaction once. Exclude pending entries.",
            )
        reminders(api.state.store)
        scheduler = BackgroundScheduler()
        scheduler.add_job(
            sync_publications,
            "interval",
            minutes=30,
            args=[api.state.store, cfg],
            max_instances=1,
        )
        scheduler.add_job(
            reminders, "interval", minutes=30, args=[api.state.store], max_instances=1
        )
        scheduler.start()
        event("startup")
        try:
            yield
        finally:
            scheduler.shutdown()
            api.state.store.close()

    api = FastAPI(title="IntelliResolve", lifespan=lifespan)
    api.state.cfg = cfg
    api.state.sessions = {}
    api.state.failures = {}
    api.include_router(router)

    @api.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse(
            {"detail": "Invalid input. Check lengths and required fields."}, 422
        )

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
