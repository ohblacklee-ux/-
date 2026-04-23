from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.db.init_db import init_db
from app.services.container import get_container


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    container = get_container()
    await init_db()
    await container.demo_seed_service.seed_if_needed()
    await container.scheduler_service.bootstrap()
    container.scheduler_service.start()
    try:
        yield
    finally:
        container.scheduler_service.shutdown()


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=settings.api_prefix)
