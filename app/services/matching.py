"""Motor de matching: priorización de deliveries para comunas sobrecargadas."""

import json
from datetime import datetime, timedelta, date
from typing import Optional

import structlog
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    ContactAttempt,
    Delivery,
    DeliveryResponse,
    EstadoContacto,
    EstadoDelivery,
    LabelRespuesta,
    MatchingResult,
    SupportRequest,
    EstadoSolicitud,
    Comuna,
)

logger = structlog.get_logger(__name__)
settings = get_settings()


def _get_comunas_vecinas(db: Session, comuna: str) -> list[str]:
    """Obtiene comunas vecinas desde el catálogo."""
    comuna_record = db.query(Comuna).filter(
        (Comuna.nombre == comuna) | (Comuna.nombre_normalizado == comuna.lower())
    ).first()

    if comuna_record and comuna_record.comunas_vecinas:
        try:
            return json.loads(comuna_record.comunas_vecinas)
        except json.JSONDecodeError:
            return []
    return []


def _was_recently_contacted(db: Session, delivery_id: int) -> bool:
    """Verifica si el delivery fue contactado recientemente."""
    ventana = datetime.utcnow() - timedelta(hours=settings.VENTANA_ANTI_RECONTACTO_HORAS)

    recent = db.query(ContactAttempt).filter(
        ContactAttempt.delivery_id == delivery_id,
        ContactAttempt.created_at >= ventana,
        ContactAttempt.estado.in_([EstadoContacto.ENVIADO, EstadoContacto.ENTREGADO]),
    ).first()

    return recent is not None


def _recently_rejected(db: Session, delivery_id: int) -> bool:
    """Verifica si el delivery rechazó en la ventana operativa actual."""
    ventana = datetime.utcnow() - timedelta(hours=settings.VENTANA_ANTI_RECONTACTO_HORAS)

    rejection = db.query(DeliveryResponse).filter(
        DeliveryResponse.delivery_id == delivery_id,
        DeliveryResponse.label == LabelRespuesta.RECHAZA,
        DeliveryResponse.created_at >= ventana,
    ).first()

    return rejection is not None


def _delivery_covers_comuna(delivery: Delivery, target_comuna: str) -> bool:
    """Verifica si el delivery puede cubrir la comuna objetivo."""
    # Misma comuna
    if delivery.comuna_residencia.lower() == target_comuna.lower():
        return True

    # Comunas de cobertura
    if delivery.comunas_cobertura:
        try:
            coberturas = json.loads(delivery.comunas_cobertura)
            return any(c.lower() == target_comuna.lower() for c in coberturas)
        except (json.JSONDecodeError, TypeError):
            pass

    return False


def _calculate_score(
    db: Session,
    delivery: Delivery,
    target_comuna: str,
    fecha: date,
    comunas_vecinas: list[str],
) -> dict:
    """
    Calcula el score híbrido para un delivery respecto a una comuna.

    Retorna dict con desglose de scores.
    """
    score = {
        "proximidad": 0.0,
        "disponibilidad": 0.0,
        "fidelizacion": 0.0,
        "capacidad": 0.0,
        "historico": 0.0,
        "total": 0.0,
        "elegible": True,
        "motivo_exclusion": None,
    }

    # --- Filtros de elegibilidad ---
    if delivery.estado != EstadoDelivery.ACTIVO:
        score["elegible"] = False
        score["motivo_exclusion"] = f"Estado no activo: {delivery.estado.value}"
        return score

    if not delivery.telefono:
        score["elegible"] = False
        score["motivo_exclusion"] = "Sin teléfono válido"
        return score

    if _recently_rejected(db, delivery.id):
        score["elegible"] = False
        score["motivo_exclusion"] = "Rechazó recientemente en ventana operativa"
        return score

    if _was_recently_contacted(db, delivery.id):
        score["elegible"] = False
        score["motivo_exclusion"] = "Ya contactado en ventana anti-recontacto"
        return score

    # --- Score de proximidad ---
    if delivery.comuna_residencia.lower() == target_comuna.lower():
        score["proximidad"] = settings.SCORE_MISMA_COMUNA
    elif any(v.lower() == delivery.comuna_residencia.lower() for v in comunas_vecinas):
        score["proximidad"] = settings.SCORE_COMUNA_VECINA
    elif _delivery_covers_comuna(delivery, target_comuna):
        score["proximidad"] = settings.SCORE_COMUNA_VECINA
    else:
        # No cubre la comuna, marcar como no elegible en primera instancia
        # pero podría incluirse en búsqueda expandida
        score["elegible"] = False
        score["motivo_exclusion"] = "No cubre la comuna requerida"
        return score

    # --- Score de disponibilidad ---
    if delivery.disponibilidad_hoy:
        score["disponibilidad"] = settings.SCORE_DISPONIBLE_HOY

    # --- Score de fidelización ---
    if delivery.fidelizacion_score and delivery.fidelizacion_score >= 0.7:
        score["fidelizacion"] = settings.SCORE_ALTA_FIDELIZACION
    elif delivery.fidelizacion_score and delivery.fidelizacion_score >= 0.5:
        score["fidelizacion"] = settings.SCORE_ALTA_FIDELIZACION * 0.5
    elif delivery.fidelizacion_score and delivery.fidelizacion_score < settings.FIDELIZACION_MINIMA:
        score["fidelizacion"] = -5  # Penalización

    # --- Score de capacidad ---
    if delivery.capacidad_paquetes_dia and delivery.capacidad_paquetes_dia > 0:
        if delivery.capacidad_paquetes_dia >= settings.CAPACIDAD_PROMEDIO_POR_DELIVERY:
            score["capacidad"] = settings.SCORE_CAPACIDAD_SUFICIENTE
        else:
            # Proporcional
            ratio = delivery.capacidad_paquetes_dia / settings.CAPACIDAD_PROMEDIO_POR_DELIVERY
            score["capacidad"] = settings.SCORE_CAPACIDAD_SUFICIENTE * ratio

    # --- Score histórico ---
    if delivery.tasa_aceptacion and delivery.tasa_aceptacion >= 0.7:
        score["historico"] = settings.SCORE_ALTA_TASA_ACEPTACION
    elif delivery.tasa_aceptacion and delivery.tasa_aceptacion >= 0.5:
        score["historico"] = settings.SCORE_ALTA_TASA_ACEPTACION * 0.5
    elif delivery.tasa_aceptacion and delivery.tasa_aceptacion < settings.TASA_ACEPTACION_MINIMA_PRIMERA_TANDA:
        score["historico"] = -5  # Penalización leve

    # Buen desempeño reciente
    if delivery.ultima_participacion:
        days_since = (datetime.utcnow() - delivery.ultima_participacion).days
        if days_since <= 7:
            score["historico"] += settings.SCORE_BUEN_DESEMPENO

    # --- Total ---
    score["total"] = (
        score["proximidad"]
        + score["disponibilidad"]
        + score["fidelizacion"]
        + score["capacidad"]
        + score["historico"]
    )

    return score


def run_matching(
    db: Session,
    support_request: SupportRequest,
    expand_search: bool = True,
) -> list[dict]:
    """
    Ejecuta el matching para una solicitud de apoyo.

    Args:
        db: Sesión de base de datos.
        support_request: Solicitud de apoyo.
        expand_search: Si True, busca también en comunas vecinas si no hay suficientes.

    Returns:
        Lista rankeada de deliveries con scores.
    """
    target_comuna = support_request.comuna
    fecha = support_request.fecha

    logger.info(
        "Iniciando matching",
        comuna=target_comuna,
        fecha=str(fecha),
        necesidad=support_request.necesidad_apoyo,
    )

    comunas_vecinas = _get_comunas_vecinas(db, target_comuna)

    # Obtener deliveries activos
    deliveries = db.query(Delivery).filter(
        Delivery.estado == EstadoDelivery.ACTIVO
    ).all()

    scored = []

    for delivery in deliveries:
        score_data = _calculate_score(db, delivery, target_comuna, fecha, comunas_vecinas)

        result = {
            "delivery_id": delivery.id,
            "delivery_ext_id": delivery.delivery_id,
            "nombre": delivery.nombre,
            "telefono": delivery.telefono,
            "comuna_residencia": delivery.comuna_residencia,
            **{f"score_{k}": v for k, v in score_data.items() if k not in ("elegible", "motivo_exclusion", "total")},
            "score_total": score_data["total"],
            "elegible": score_data["elegible"],
            "motivo_exclusion": score_data["motivo_exclusion"],
        }
        scored.append(result)

    # Si no hay suficientes elegibles y expand_search está activado
    elegibles = [s for s in scored if s["elegible"]]
    if len(elegibles) < support_request.repartidores_necesarios and expand_search:
        logger.info(
            "Expandiendo búsqueda a comunas vecinas",
            comuna=target_comuna,
            elegibles_actuales=len(elegibles),
            necesarios=support_request.repartidores_necesarios,
        )
        # Marcar como elegibles a los de comunas vecinas que no cubrían directamente
        # Estos ya deberían estar incluidos por el scoring, pero rebajar umbral
        for s in scored:
            if not s["elegible"] and s["motivo_exclusion"] == "No cubre la comuna requerida":
                # Verificar si está en comuna vecina
                d = db.query(Delivery).get(s["delivery_id"])
                if d and any(v.lower() == d.comuna_residencia.lower() for v in comunas_vecinas):
                    s["elegible"] = True
                    s["motivo_exclusion"] = None
                    s["score_proximidad"] = settings.SCORE_COMUNA_VECINA
                    s["score_total"] = (
                        s["score_proximidad"]
                        + s["score_disponibilidad"]
                        + s["score_fidelizacion"]
                        + s["score_capacidad"]
                        + s["score_historico"]
                    )

    # Ordenar: elegibles primero, luego por score_total desc, tasa_aceptacion desc
    scored.sort(key=lambda x: (
        not x["elegible"],
        -x["score_total"],
    ))

    # Asignar ranking
    for i, s in enumerate(scored):
        s["posicion_ranking"] = i + 1

    # Guardar resultados en DB
    _save_matching_results(db, support_request, scored)

    # Actualizar estado de la solicitud
    support_request.estado = EstadoSolicitud.EN_PROCESO
    db.commit()

    logger.info(
        "Matching completado",
        comuna=target_comuna,
        total_evaluados=len(scored),
        elegibles=len([s for s in scored if s["elegible"]]),
    )

    return scored


def _save_matching_results(db: Session, support_request: SupportRequest, scored: list[dict]):
    """Persiste los resultados del matching."""
    # Limpiar resultados previos
    db.query(MatchingResult).filter(
        MatchingResult.support_request_id == support_request.id
    ).delete()

    for s in scored:
        mr = MatchingResult(
            support_request_id=support_request.id,
            delivery_id=s["delivery_id"],
            score_total=s["score_total"],
            score_proximidad=s["score_proximidad"],
            score_disponibilidad=s["score_disponibilidad"],
            score_fidelizacion=s["score_fidelizacion"],
            score_capacidad=s["score_capacidad"],
            score_historico=s["score_historico"],
            posicion_ranking=s["posicion_ranking"],
            elegible=s["elegible"],
            motivo_exclusion=s["motivo_exclusion"],
        )
        db.add(mr)

    db.commit()


def get_shortlist(
    db: Session,
    support_request_id: int,
    max_candidates: Optional[int] = None,
) -> list[dict]:
    """Obtiene la shortlist de deliveries elegibles para una solicitud."""
    query = db.query(MatchingResult).filter(
        MatchingResult.support_request_id == support_request_id,
        MatchingResult.elegible == True,
    ).order_by(MatchingResult.posicion_ranking)

    if max_candidates:
        query = query.limit(max_candidates)

    results = query.all()

    shortlist = []
    for mr in results:
        delivery = db.query(Delivery).get(mr.delivery_id)
        if delivery:
            shortlist.append({
                "matching_id": mr.id,
                "delivery_id": delivery.id,
                "delivery_ext_id": delivery.delivery_id,
                "nombre": delivery.nombre,
                "telefono": delivery.telefono,
                "comuna_residencia": delivery.comuna_residencia,
                "score_total": mr.score_total,
                "posicion_ranking": mr.posicion_ranking,
            })

    return shortlist
