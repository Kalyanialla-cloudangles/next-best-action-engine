import logging
import sys
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from nba_system.api.middleware import setup_middleware
from nba_system.api.routes import router
from nba_system.auth.auth_routes import auth_router
from nba_system.config.settings import settings
from nba_system.features.feature_cache import feature_cache
from nba_system.services.csv_loader import csv_loader
from nba_system.utils.logger import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)

    csv_loader.load_all()
    csv_loader.normalize_customer_ids()
    logger.info("CSV data loaded successfully")

    feature_cache.connect()

    from nba_system.models.model_registry import model_registry
    logger.info("Pre-loaded %d models", model_registry.loaded_count)

    # ── PostgreSQL initialisation (additive — does not affect CSV/Redis) ──────
    _init_postgres()

    yield

    logger.info("Shutting down %s", settings.app_name)
    feature_cache.disconnect()


def _init_postgres() -> None:
    """
    Initialise the PostgreSQL persistence layer.
    Runs create_all (safe, never drops tables) and seeds default users.
    Failures are logged as warnings — the app continues without PostgreSQL.
    """
    # Make the database package importable by adding backend/ to sys.path
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    try:
        from database.init_db import initialise_database
        success = initialise_database(settings.database_url)
        if success:
            logger.info("PostgreSQL connected and tables verified")
            try:
                from database.seed import seed_default_users
                seed_default_users()
            except Exception as seed_exc:
                logger.debug("Seed step skipped: %s", seed_exc)
        else:
            logger.warning("PostgreSQL unavailable — running in CSV-only mode")
    except Exception as exc:
        logger.warning("PostgreSQL init failed (non-critical): %s", exc)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    origins = [o.strip() for o in settings.cors_origins.split(",")]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    setup_middleware(app)

    app.include_router(router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])

    @app.get("/")
    async def root():
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
        }

    return app


app = create_app()
