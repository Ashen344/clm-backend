import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import connect_mongo, close_mongo, connect_elastic, close_elastic
from app.exceptions import CLMException
from app.middleware.error_handlers import (
    clm_exception_handler,
    validation_exception_handler,
    generic_exception_handler,
)
from app.middleware.auth import AuthMiddleware

# Routers
from app.routers import contracts, workflows, approvals, dashboard

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup & shutdown — connect/disconnect DBs."""
    await connect_mongo()
    try:
        await connect_elastic()
    except Exception as e:
        logging.warning("Elasticsearch not available: %s", e)
    yield
    await close_mongo()
    await close_elastic()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# ── CORS — mirrors CorsConfig.java ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Authorization", "X-Rate-Limit-Remaining"],
    max_age=3600,
)

# ── Auth — mirrors SecurityConfig + AuthenticationFilter ──
app.add_middleware(AuthMiddleware)

# ── Exception handlers — mirrors AbstractController @ExceptionHandler ──
app.add_exception_handler(CLMException, clm_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# ── Routers ──
app.include_router(contracts.router)
app.include_router(workflows.router)
app.include_router(approvals.router)
app.include_router(dashboard.router)


@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}
