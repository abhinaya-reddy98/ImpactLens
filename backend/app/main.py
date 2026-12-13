"""FastAPI application factory and error handling."""
import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.api import routes_analytics, routes_data
from app.config import get_settings
from app.services.evaluation_service import CampaignNotFound

logger = logging.getLogger("impactlens")


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper(),
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = FastAPI(title="ImpactLens API", version="1.0.0",
                  description="Energy-efficiency campaign evaluation for a simulated utility.")
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        logger.info("%s %s -> %s (%.0f ms)", request.method, request.url.path,
                    response.status_code, 1000 * (time.perf_counter() - start))
        return response

    @app.exception_handler(CampaignNotFound)
    async def not_found(_, exc):
        return JSONResponse({"detail": str(exc)}, status_code=404)

    @app.exception_handler(ValueError)
    async def bad_value(_, exc):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.exception_handler(OperationalError)
    async def db_down(_, exc):
        logger.error("Database unavailable: %s", exc.orig)
        return JSONResponse({"detail": "Database is unavailable. Is PostgreSQL running?"},
                            status_code=503)

    @app.exception_handler(ProgrammingError)
    async def db_schema(_, exc):
        logger.error("Database query failed: %s", exc.orig)
        return JSONResponse({"detail": "Database query failed. Has the schema been initialised?"},
                            status_code=503)

    app.include_router(routes_data.router)
    app.include_router(routes_analytics.router)
    return app


app = create_app()
