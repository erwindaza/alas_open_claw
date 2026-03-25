"""Servicio de dashboard y métricas operativas."""

from datetime import date, datetime
from typing import Optional

import structlog
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    Assignment,
    CommuneDemand,
    ContactAttempt,
    Delivery,
    DeliveryResponse,
    EstadoAsignacion,
    EstadoContacto,
    EstadoDelivery,
    LabelRespuesta,
    SupportRequest,
)

logger = structlog.get_logger(__name__)


def get_dashboard_summary(db: Session, fecha: date) -> dict:
    """Genera el resumen operativo del dashboard para una fecha."""

    # Comunas sobrecargadas
    demands = db.query(CommuneDemand).filter(
        CommuneDemand.fecha == fecha,
        CommuneDemand.necesidad_apoyo > 0,
    ).all()

    total_excedentes = sum(d.necesidad_apoyo or 0 for d in demands)

    # Contactos del día
    total_contactados = db.query(ContactAttempt).filter(
        func.date(ContactAttempt.created_at) == fecha,
        ContactAttempt.estado == EstadoContacto.ENVIADO,
    ).count()

    # Respuestas
    responses = db.query(DeliveryResponse).filter(
        func.date(DeliveryResponse.created_at) == fecha,
    ).all()

    aceptaciones = sum(1 for r in responses if r.label == LabelRespuesta.ACEPTA)
    rechazos = sum(1 for r in responses if r.label == LabelRespuesta.RECHAZA)
    sin_respuesta = total_contactados - len(responses)

    # Asignaciones confirmadas
    asignaciones = db.query(Assignment).filter(
        Assignment.fecha == fecha,
        Assignment.estado == EstadoAsignacion.CONFIRMADO,
    ).count()

    # Tasa de aceptación
    tasa_aceptacion = 0.0
    if len(responses) > 0:
        tasa_aceptacion = aceptaciones / len(responses)

    # Detalle por comuna
    comunas_detail = []
    for d in demands:
        # Contar contactados por comuna
        sr = db.query(SupportRequest).filter(
            SupportRequest.comuna == d.comuna,
            SupportRequest.fecha == fecha,
        ).first()

        contactados_comuna = 0
        aceptados_comuna = 0
        rechazados_comuna = 0
        asignados_comuna = 0

        if sr:
            contactados_comuna = db.query(ContactAttempt).filter(
                ContactAttempt.support_request_id == sr.id,
                ContactAttempt.estado == EstadoContacto.ENVIADO,
            ).count()

            resp_comuna = db.query(DeliveryResponse).join(ContactAttempt).filter(
                ContactAttempt.support_request_id == sr.id,
            ).all()
            aceptados_comuna = sum(1 for r in resp_comuna if r.label == LabelRespuesta.ACEPTA)
            rechazados_comuna = sum(1 for r in resp_comuna if r.label == LabelRespuesta.RECHAZA)

            asignados_comuna = db.query(Assignment).filter(
                Assignment.support_request_id == sr.id,
                Assignment.estado == EstadoAsignacion.CONFIRMADO,
            ).count()

        comunas_detail.append({
            "comuna": d.comuna,
            "volumen_paquetes": d.volumen_paquetes,
            "capacidad_oficial": d.capacidad_delivery_oficial,
            "necesidad_apoyo": d.necesidad_apoyo or 0,
            "backlog": d.backlog or 0,
            "prioridad": d.prioridad_operativa.value if d.prioridad_operativa else "media",
            "contactados": contactados_comuna,
            "aceptados": aceptados_comuna,
            "rechazados": rechazados_comuna,
            "asignados": asignados_comuna,
            "cubierto": asignados_comuna > 0,
        })

    return {
        "fecha": fecha,
        "total_comunas_sobrecargadas": len(demands),
        "total_paquetes_excedentes": total_excedentes,
        "total_deliveries_contactados": total_contactados,
        "total_aceptaciones": aceptaciones,
        "total_rechazos": rechazos,
        "total_sin_respuesta": max(0, sin_respuesta),
        "total_asignaciones_confirmadas": asignaciones,
        "tasa_aceptacion_global": round(tasa_aceptacion, 4),
        "comunas": comunas_detail,
    }


def get_delivery_performance(db: Session) -> list[dict]:
    """Obtiene métricas de performance por delivery."""
    deliveries = db.query(Delivery).filter(
        Delivery.estado == EstadoDelivery.ACTIVO
    ).all()

    performance = []
    for d in deliveries:
        total_contactos = db.query(ContactAttempt).filter(
            ContactAttempt.delivery_id == d.id
        ).count()

        total_respuestas = db.query(DeliveryResponse).filter(
            DeliveryResponse.delivery_id == d.id
        ).count()

        total_aceptaciones = db.query(DeliveryResponse).filter(
            DeliveryResponse.delivery_id == d.id,
            DeliveryResponse.label == LabelRespuesta.ACEPTA,
        ).count()

        total_asignaciones = db.query(Assignment).filter(
            Assignment.delivery_id == d.id,
            Assignment.estado.in_([EstadoAsignacion.CONFIRMADO, EstadoAsignacion.COMPLETADO]),
        ).count()

        tasa = total_aceptaciones / total_respuestas if total_respuestas > 0 else 0.0

        performance.append({
            "delivery_id": d.id,
            "delivery_ext_id": d.delivery_id,
            "nombre": d.nombre,
            "comuna_residencia": d.comuna_residencia,
            "fidelizacion_score": d.fidelizacion_score,
            "total_contactos": total_contactos,
            "total_respuestas": total_respuestas,
            "total_aceptaciones": total_aceptaciones,
            "total_asignaciones": total_asignaciones,
            "tasa_aceptacion_calculada": round(tasa, 4),
        })

    # Ordenar por tasa de aceptación desc
    performance.sort(key=lambda x: (-x["tasa_aceptacion_calculada"], -x["total_asignaciones"]))

    return performance
