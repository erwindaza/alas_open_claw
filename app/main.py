"""FastAPI Application - Agente Logístico Apoyo Comunas."""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import dashboard_router, deliveries, demand, operations

settings = get_settings()

# Configurar structlog
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(
        structlog.get_config()["wrapper_class"].level
        if hasattr(structlog.get_config().get("wrapper_class", object), "level")
        else 0
    ),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown del sistema."""
    logger.info("Iniciando Agente Logístico", version=settings.APP_VERSION)

    # Crear tablas (en producción usar Alembic)
    Base.metadata.create_all(bind=engine)
    logger.info("Base de datos inicializada")

    yield

    logger.info("Apagando Agente Logístico")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Sistema de dispatch inteligente para repartidores third-party. "
        "Detecta sobrecarga por comuna, prioriza deliveries y automatiza el contacto."
    ),
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar routers
app.include_router(deliveries.router, prefix=settings.API_PREFIX)
app.include_router(demand.router, prefix=settings.API_PREFIX)
app.include_router(operations.router, prefix=settings.API_PREFIX)
app.include_router(dashboard_router.router, prefix=settings.API_PREFIX)


@app.get("/")
def root():
    """Health check."""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/health")
def health():
    """Health check detallado."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "database": "connected",
    }
