"""Dellivery NDR Rescue — FastAPI application entrypoint."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.agent.llm import is_llm_enabled
from app.api import brands, conversations, eval_hooks, metrics, ops, webhooks
from app.config import get_settings
from app.db import get_engine, get_session_factory, init_db
from app.logging_utils import configure_logging, get_logger
from app.services.brand_service import seed_default_brands
from app.services.scheduler import run_scheduler_loop

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    await init_db()
    factory = get_session_factory()
    async with factory() as db:
        await seed_default_brands(db)

    stop_event = asyncio.Event()
    scheduler_task = None
    if settings.enable_scheduler:
        scheduler_task = asyncio.create_task(run_scheduler_loop(stop_event))
    logger.info(
        "Dellivery NDR Rescue started (eval_hooks=%s, llm_enabled=%s, voice=%s)",
        settings.enable_eval_hooks,
        is_llm_enabled(),
        settings.voice_provider,
    )
    try:
        yield
    finally:
        stop_event.set()
        if scheduler_task:
            scheduler_task.cancel()
            try:
                await scheduler_task
            except asyncio.CancelledError:
                pass


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Dellivery NDR Rescue API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/healthz")
    async def healthz() -> dict:
        db_ok = False
        try:
            async with get_engine().connect() as conn:
                await conn.execute(text("SELECT 1"))
            db_ok = True
        except Exception as exc:
            logger.warning("Healthcheck DB error: %s", exc)
        return {
            "ok": db_ok,
            "db": "up" if db_ok else "down",
            "eval_hooks_enabled": settings.enable_eval_hooks,
            "llm_enabled": is_llm_enabled(),
            "llm_provider": settings.llm_provider,
            "voice_provider": settings.voice_provider,
        }

    app.include_router(eval_hooks.router)
    app.include_router(conversations.router)
    app.include_router(brands.router)
    app.include_router(metrics.router)
    app.include_router(webhooks.router)
    app.include_router(ops.router)
    return app


app = create_app()
