"""Application factory. Start with: uvicorn app.main:app"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import __version__
from app.api import market, sources
from app.api.deps import Services
from app.config import Settings, get_settings
from app.database import Base, build_engine, build_session_factory
from app.errors import AppError
from app.providers.alpha_vantage import AlphaVantageProvider
from app.providers.csv_import import CsvProvider
from app.providers.demo import DemoProvider
from app.providers.registry import ProviderRegistry
from app.services.market import MarketService
from app.services.watchlist import WatchlistService

logger = logging.getLogger(__name__)

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def error_response(status: int, code: str, message: str, details: list[str] | None = None):
    return JSONResponse(
        {"error": {"code": code, "message": message, "details": details or []}}, status
    )


def create_app(
    settings: Settings | None = None, http_client: httpx.Client | None = None
) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    # httpx logs full request URLs, and Alpha Vantage expects the API key in the URL.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    engine = build_engine(settings.database_url)
    sessions = build_session_factory(engine)
    csv_provider = CsvProvider(sessions)
    alpha_vantage = AlphaVantageProvider(settings, sessions, http_client)
    registry = ProviderRegistry([DemoProvider(), csv_provider, alpha_vantage])

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(engine)
        yield
        alpha_vantage.close()
        engine.dispose()

    app = FastAPI(title="MarketMind API", version=__version__, lifespan=lifespan)
    app.state.services = Services(
        settings=settings,
        registry=registry,
        market=MarketService(registry),
        watchlist=WatchlistService(sessions),
        csv=csv_provider,
        alpha_vantage=alpha_vantage,
    )

    @app.middleware("http")
    async def reject_foreign_writes(request: Request, call_next):
        """Stop other websites from changing local data through the user's browser.

        CORS alone does not cover this: simple form posts are sent without a preflight.
        """
        origin = request.headers.get("origin")
        if (
            request.method not in SAFE_METHODS
            and origin is not None
            and origin not in settings.cors_origin_list
        ):
            return error_response(403, "forbidden_origin", "This origin is not allowed.")
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_host_list)

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, error: AppError):
        return error_response(error.status_code, error.code, error.message, error.details)

    @app.exception_handler(RequestValidationError)
    async def handle_invalid_request(_request: Request, error: RequestValidationError):
        details = [f"{item['loc'][-1]}: {item['msg']}" for item in error.errors()]
        return error_response(422, "invalid_request", "Some values are not valid.", details)

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, error: Exception):
        logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=error)
        return error_response(500, "internal_error", "Something went wrong on the server.")

    app.include_router(market.router)
    app.include_router(sources.router)
    return app


app = create_app()
