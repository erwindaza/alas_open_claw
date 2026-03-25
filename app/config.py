"""Configuración central del sistema."""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuración del sistema con variables de entorno."""

    # --- App ---
    APP_NAME: str = "Agente Logístico - Apoyo Comunas"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # --- Database ---
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/agente_logistico"
    DATABASE_ECHO: bool = False

    # --- API ---
    API_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8501"]

    # --- WhatsApp / Contacto ---
    WHATSAPP_API_URL: Optional[str] = None
    WHATSAPP_API_TOKEN: Optional[str] = None
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_FROM_NUMBER: Optional[str] = None
    SMS_GATEWAY_URL: Optional[str] = None
    SMS_GATEWAY_TOKEN: Optional[str] = None

    # --- Matching Engine ---
    SCORE_MISMA_COMUNA: int = 40
    SCORE_COMUNA_VECINA: int = 20
    SCORE_ALTA_FIDELIZACION: int = 20
    SCORE_ALTA_TASA_ACEPTACION: int = 15
    SCORE_DISPONIBLE_HOY: int = 30
    SCORE_CAPACIDAD_SUFICIENTE: int = 25
    SCORE_BUEN_DESEMPENO: int = 10

    # --- Reglas de negocio ---
    UMBRAL_SOBRECARGA_CONTACTO_INMEDIATO: int = 50
    VENTANA_ANTI_RECONTACTO_HORAS: int = 8
    CAPACIDAD_PROMEDIO_POR_DELIVERY: int = 30
    FIDELIZACION_MINIMA: float = 0.3
    TASA_ACEPTACION_MINIMA_PRIMERA_TANDA: float = 0.4

    # --- Uploads ---
    UPLOAD_DIR: str = "uploads"

    # --- GCP ---
    GCP_PROJECT_ID: Optional[str] = None
    GCP_REGION: str = "us-central1"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "case_sensitive": True}


@lru_cache
def get_settings() -> Settings:
    """Retorna la configuración (singleton cacheado)."""
    return Settings()
