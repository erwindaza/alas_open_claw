"""Pydantic schemas para validación y serialización."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator
import phonenumbers


# ==================== Delivery ====================

class DeliveryBase(BaseModel):
    delivery_id: str
    nombre: str
    telefono: str
    comuna_residencia: str
    comunas_cobertura: Optional[list[str]] = None
    vehiculo: Optional[str] = None
    capacidad_paquetes_dia: Optional[int] = None
    fidelizacion_score: Optional[float] = Field(default=0.5, ge=0.0, le=1.0)
    disponibilidad_hoy: Optional[bool] = False
    disponibilidad_manana: Optional[bool] = False
    horario_disponible: Optional[str] = None
    estado: str = "activo"
    ultima_participacion: Optional[datetime] = None
    tasa_aceptacion: Optional[float] = Field(default=0.0, ge=0.0, le=1.0)
    observaciones: Optional[str] = None

    @field_validator("telefono")
    @classmethod
    def validate_telefono(cls, v: str) -> str:
        """Normaliza teléfono a formato internacional."""
        v = v.strip().replace(" ", "").replace("-", "")
        if not v.startswith("+"):
            # Asumir Chile por defecto
            if v.startswith("56"):
                v = f"+{v}"
            elif v.startswith("9") and len(v) == 9:
                v = f"+56{v}"
            else:
                v = f"+56{v}"
        try:
            parsed = phonenumbers.parse(v, None)
            if not phonenumbers.is_valid_number(parsed):
                raise ValueError(f"Teléfono inválido: {v}")
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        except phonenumbers.NumberParseException:
            raise ValueError(f"No se pudo parsear el teléfono: {v}")


class DeliveryCreate(DeliveryBase):
    pass


class DeliveryRead(DeliveryBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DeliveryListResponse(BaseModel):
    total: int
    deliveries: list[DeliveryRead]


# ==================== Demanda por Comuna ====================

class DemandBase(BaseModel):
    fecha: date
    comuna: str
    volumen_paquetes: int = Field(ge=0)
    capacidad_delivery_oficial: int = Field(ge=0)
    backlog: Optional[int] = Field(default=0, ge=0)
    prioridad_operativa: Optional[str] = "media"

    @field_validator("prioridad_operativa")
    @classmethod
    def validate_prioridad(cls, v: str) -> str:
        allowed = {"baja", "media", "alta", "critica"}
        if v and v.lower() not in allowed:
            raise ValueError(f"Prioridad debe ser una de: {allowed}")
        return v.lower() if v else "media"


class DemandCreate(DemandBase):
    pass


class DemandRead(DemandBase):
    id: int
    necesidad_apoyo: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ==================== Sobrecarga ====================

class OverloadInfo(BaseModel):
    comuna: str
    fecha: date
    volumen_paquetes: int
    capacidad_oficial: int
    necesidad_apoyo: int
    backlog: int
    prioridad_operativa: str
    repartidores_necesarios: int


class OverloadListResponse(BaseModel):
    total: int
    fecha: date
    comunas_sobrecargadas: list[OverloadInfo]


# ==================== Matching ====================

class MatchingScore(BaseModel):
    delivery_id: int
    delivery_ext_id: str
    nombre: str
    telefono: str
    comuna_residencia: str
    score_total: float
    score_proximidad: float
    score_disponibilidad: float
    score_fidelizacion: float
    score_capacidad: float
    score_historico: float
    posicion_ranking: int
    elegible: bool
    motivo_exclusion: Optional[str] = None


class MatchingRunRequest(BaseModel):
    fecha: date
    comuna: Optional[str] = None


class MatchingRunResponse(BaseModel):
    comuna: str
    fecha: date
    necesidad_apoyo: int
    repartidores_necesarios: int
    support_request_id: int
    candidatos: list[MatchingScore]


# ==================== Contacto ====================

class ContactSendRequest(BaseModel):
    support_request_id: int
    canal: str = "whatsapp"
    max_contactos: Optional[int] = None


class ContactSendResponse(BaseModel):
    total_enviados: int
    total_fallidos: int
    detalles: list[dict]


# ==================== Webhook Respuestas ====================

class ResponseWebhook(BaseModel):
    external_message_id: Optional[str] = None
    telefono: Optional[str] = None
    texto: str
    timestamp: Optional[datetime] = None


class ResponseClassified(BaseModel):
    delivery_id: int
    nombre: str
    texto_original: str
    label: str
    capacidad_ofrecida: Optional[int] = None
    horario_ofrecido: Optional[str] = None
    condiciones: Optional[str] = None


# ==================== Asignaciones ====================

class AssignmentConfirmRequest(BaseModel):
    support_request_id: int
    delivery_ids: list[int]
    punto_inicio: Optional[str] = None
    volumen_por_delivery: Optional[int] = None


class AssignmentRead(BaseModel):
    id: int
    delivery_id: int
    nombre_delivery: Optional[str] = None
    comuna: str
    fecha: date
    volumen_asignado: Optional[int] = None
    punto_inicio: Optional[str] = None
    estado: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ==================== Dashboard ====================

class DashboardSummary(BaseModel):
    fecha: date
    total_comunas_sobrecargadas: int
    total_paquetes_excedentes: int
    total_deliveries_contactados: int
    total_aceptaciones: int
    total_rechazos: int
    total_sin_respuesta: int
    total_asignaciones_confirmadas: int
    tasa_aceptacion_global: float
    comunas: list[dict]


# ==================== Excel Import ====================

class ExcelImportResult(BaseModel):
    total_filas: int
    importados: int
    errores: int
    duplicados: int
    detalle_errores: list[dict]
