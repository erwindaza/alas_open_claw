"""Modelos SQLAlchemy del sistema logístico."""

from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


# ---------- Enums ----------

import enum


class EstadoDelivery(str, enum.Enum):
    ACTIVO = "activo"
    INACTIVO = "inactivo"
    BLOQUEADO = "bloqueado"


class PrioridadOperativa(str, enum.Enum):
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


class CanalContacto(str, enum.Enum):
    WHATSAPP = "whatsapp"
    SMS = "sms"
    LLAMADA = "llamada"
    EMAIL = "email"


class EstadoContacto(str, enum.Enum):
    PENDIENTE = "pendiente"
    ENVIADO = "enviado"
    ENTREGADO = "entregado"
    LEIDO = "leido"
    RESPONDIDO = "respondido"
    FALLIDO = "fallido"


class LabelRespuesta(str, enum.Enum):
    ACEPTA = "acepta"
    RECHAZA = "rechaza"
    CONDICIONAL = "condicional"
    SIN_RESPUESTA = "sin_respuesta"


class EstadoAsignacion(str, enum.Enum):
    PRESELECCIONADO = "preseleccionado"
    CONFIRMADO = "confirmado"
    EN_CURSO = "en_curso"
    COMPLETADO = "completado"
    CANCELADO = "cancelado"


class EstadoSolicitud(str, enum.Enum):
    CREADA = "creada"
    EN_PROCESO = "en_proceso"
    CUBIERTA = "cubierta"
    PARCIALMENTE_CUBIERTA = "parcialmente_cubierta"
    NO_CUBIERTA = "no_cubierta"
    CERRADA = "cerrada"


# ---------- Tablas ----------


class Comuna(Base):
    """Catálogo de comunas y relaciones de cercanía."""
    __tablename__ = "communes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(120), nullable=False, unique=True, index=True)
    nombre_normalizado = Column(String(120), nullable=False, unique=True, index=True)
    region = Column(String(120), nullable=True)
    latitud = Column(Float, nullable=True)
    longitud = Column(Float, nullable=True)
    comunas_vecinas = Column(Text, nullable=True, comment="JSON array de nombres normalizados")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Delivery(Base):
    """Datos maestros del repartidor third-party."""
    __tablename__ = "deliveries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    delivery_id = Column(String(50), nullable=False, unique=True, index=True)
    nombre = Column(String(200), nullable=False)
    telefono = Column(String(20), nullable=False, index=True)
    comuna_residencia = Column(String(120), nullable=False, index=True)
    comunas_cobertura = Column(Text, nullable=True, comment="JSON array de comunas")
    vehiculo = Column(String(50), nullable=True)
    capacidad_paquetes_dia = Column(Integer, nullable=True)
    fidelizacion_score = Column(Float, nullable=True, default=0.5)
    disponibilidad_hoy = Column(Boolean, nullable=True, default=False)
    disponibilidad_manana = Column(Boolean, nullable=True, default=False)
    horario_disponible = Column(String(50), nullable=True)
    estado = Column(
        Enum(EstadoDelivery, name="estado_delivery"),
        nullable=False,
        default=EstadoDelivery.ACTIVO,
    )
    ultima_participacion = Column(DateTime, nullable=True)
    tasa_aceptacion = Column(Float, nullable=True, default=0.0)
    observaciones = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    availability = relationship("DeliveryAvailability", back_populates="delivery", cascade="all, delete-orphan")
    contact_attempts = relationship("ContactAttempt", back_populates="delivery")
    responses = relationship("DeliveryResponse", back_populates="delivery")
    assignments = relationship("Assignment", back_populates="delivery")
    matching_results = relationship("MatchingResult", back_populates="delivery")

    __table_args__ = (
        UniqueConstraint("telefono", name="uq_delivery_telefono"),
        Index("ix_deliveries_estado_comuna", "estado", "comuna_residencia"),
    )


class DeliveryAvailability(Base):
    """Disponibilidad del delivery por fecha y horario."""
    __tablename__ = "delivery_availability"

    id = Column(Integer, primary_key=True, autoincrement=True)
    delivery_id = Column(Integer, ForeignKey("deliveries.id", ondelete="CASCADE"), nullable=False)
    fecha = Column(Date, nullable=False)
    disponible = Column(Boolean, nullable=False, default=True)
    horario_inicio = Column(String(10), nullable=True)
    horario_fin = Column(String(10), nullable=True)
    capacidad_disponible = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    delivery = relationship("Delivery", back_populates="availability")

    __table_args__ = (
        UniqueConstraint("delivery_id", "fecha", name="uq_availability_delivery_fecha"),
    )


class CommuneDemand(Base):
    """Volumen de paquetes por comuna y fecha."""
    __tablename__ = "commune_demand"

    id = Column(Integer, primary_key=True, autoincrement=True)
    fecha = Column(Date, nullable=False, index=True)
    comuna = Column(String(120), nullable=False, index=True)
    volumen_paquetes = Column(Integer, nullable=False)
    capacidad_delivery_oficial = Column(Integer, nullable=False)
    backlog = Column(Integer, nullable=True, default=0)
    prioridad_operativa = Column(
        Enum(PrioridadOperativa, name="prioridad_operativa"),
        nullable=True,
        default=PrioridadOperativa.MEDIA,
    )
    necesidad_apoyo = Column(Integer, nullable=True, comment="Calculado: volumen - capacidad")
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("fecha", "comuna", name="uq_demand_fecha_comuna"),
        Index("ix_demand_fecha_comuna", "fecha", "comuna"),
    )


class SupportRequest(Base):
    """Solicitudes de apoyo generadas por sobrecarga."""
    __tablename__ = "support_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    demand_id = Column(Integer, ForeignKey("commune_demand.id"), nullable=False)
    comuna = Column(String(120), nullable=False, index=True)
    fecha = Column(Date, nullable=False)
    necesidad_apoyo = Column(Integer, nullable=False)
    repartidores_necesarios = Column(Integer, nullable=False)
    estado = Column(
        Enum(EstadoSolicitud, name="estado_solicitud"),
        nullable=False,
        default=EstadoSolicitud.CREADA,
    )
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    matching_results = relationship("MatchingResult", back_populates="support_request")
    assignments = relationship("Assignment", back_populates="support_request")


class MatchingResult(Base):
    """Ranking de deliveries elegibles para una solicitud."""
    __tablename__ = "matching_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    support_request_id = Column(Integer, ForeignKey("support_requests.id"), nullable=False)
    delivery_id = Column(Integer, ForeignKey("deliveries.id"), nullable=False)
    score_total = Column(Float, nullable=False)
    score_proximidad = Column(Float, nullable=True, default=0)
    score_disponibilidad = Column(Float, nullable=True, default=0)
    score_fidelizacion = Column(Float, nullable=True, default=0)
    score_capacidad = Column(Float, nullable=True, default=0)
    score_historico = Column(Float, nullable=True, default=0)
    posicion_ranking = Column(Integer, nullable=True)
    elegible = Column(Boolean, nullable=False, default=True)
    motivo_exclusion = Column(String(300), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    support_request = relationship("SupportRequest", back_populates="matching_results")
    delivery = relationship("Delivery", back_populates="matching_results")

    __table_args__ = (
        UniqueConstraint("support_request_id", "delivery_id", name="uq_matching_request_delivery"),
    )


class ContactAttempt(Base):
    """Trazabilidad de contactos realizados."""
    __tablename__ = "contact_attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    delivery_id = Column(Integer, ForeignKey("deliveries.id"), nullable=False)
    support_request_id = Column(Integer, ForeignKey("support_requests.id"), nullable=True)
    canal = Column(Enum(CanalContacto, name="canal_contacto"), nullable=False)
    mensaje = Column(Text, nullable=True)
    estado = Column(
        Enum(EstadoContacto, name="estado_contacto"),
        nullable=False,
        default=EstadoContacto.PENDIENTE,
    )
    external_message_id = Column(String(200), nullable=True)
    enviado_at = Column(DateTime, nullable=True)
    entregado_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    delivery = relationship("Delivery", back_populates="contact_attempts")

    __table_args__ = (
        Index("ix_contact_delivery_fecha", "delivery_id", "created_at"),
    )


class DeliveryResponse(Base):
    """Respuestas recibidas y clasificadas."""
    __tablename__ = "delivery_responses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    contact_attempt_id = Column(Integer, ForeignKey("contact_attempts.id"), nullable=False)
    delivery_id = Column(Integer, ForeignKey("deliveries.id"), nullable=False)
    texto_respuesta = Column(Text, nullable=True)
    label = Column(Enum(LabelRespuesta, name="label_respuesta"), nullable=False)
    capacidad_ofrecida = Column(Integer, nullable=True)
    horario_ofrecido = Column(String(50), nullable=True)
    condiciones = Column(Text, nullable=True)
    confianza_clasificacion = Column(Float, nullable=True)
    received_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    delivery = relationship("Delivery", back_populates="responses")
    contact_attempt = relationship("ContactAttempt")


class Assignment(Base):
    """Asignaciones confirmadas."""
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    support_request_id = Column(Integer, ForeignKey("support_requests.id"), nullable=False)
    delivery_id = Column(Integer, ForeignKey("deliveries.id"), nullable=False)
    comuna = Column(String(120), nullable=False)
    fecha = Column(Date, nullable=False)
    volumen_asignado = Column(Integer, nullable=True)
    punto_inicio = Column(String(300), nullable=True)
    horario_inicio = Column(String(10), nullable=True)
    horario_fin = Column(String(10), nullable=True)
    estado = Column(
        Enum(EstadoAsignacion, name="estado_asignacion"),
        nullable=False,
        default=EstadoAsignacion.PRESELECCIONADO,
    )
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    support_request = relationship("SupportRequest", back_populates="assignments")
    delivery = relationship("Delivery", back_populates="assignments")

    __table_args__ = (
        Index("ix_assignments_comuna_fecha", "comuna", "fecha"),
    )
