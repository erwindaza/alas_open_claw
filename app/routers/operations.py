"""Router para matching, contacto, respuestas y asignaciones."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SupportRequest, EstadoSolicitud
from app.schemas import (
    AssignmentConfirmRequest,
    ContactSendRequest,
    ContactSendResponse,
    MatchingRunRequest,
    MatchingRunResponse,
    MatchingScore,
    ResponseClassified,
    ResponseWebhook,
)
from app.services.contacto import (
    classify_response,
    confirm_assignments,
    process_response_webhook,
    send_contacts,
)
from app.services.demanda import create_support_requests, detect_overload
from app.services.matching import get_shortlist, run_matching

router = APIRouter(tags=["Matching & Contacto"])


# ==================== Matching ====================

@router.post("/matching/run", response_model=list[MatchingRunResponse])
def run_matching_endpoint(
    request: MatchingRunRequest,
    db: Session = Depends(get_db),
):
    """
    Ejecuta el matching para comunas sobrecargadas.

    Si no se especifica comuna, procesa todas las sobrecargadas para la fecha.
    """
    # Detectar sobrecarga
    overloaded = detect_overload(db, request.fecha, request.comuna)
    if not overloaded:
        return []

    # Crear solicitudes de apoyo
    support_requests = create_support_requests(db, overloaded)

    results = []
    for sr in support_requests:
        scored = run_matching(db, sr)
        elegibles = [s for s in scored if s["elegible"]]

        results.append(MatchingRunResponse(
            comuna=sr.comuna,
            fecha=sr.fecha,
            necesidad_apoyo=sr.necesidad_apoyo,
            repartidores_necesarios=sr.repartidores_necesarios,
            support_request_id=sr.id,
            candidatos=[
                MatchingScore(
                    delivery_id=s["delivery_id"],
                    delivery_ext_id=s["delivery_ext_id"],
                    nombre=s["nombre"],
                    telefono=s["telefono"],
                    comuna_residencia=s["comuna_residencia"],
                    score_total=s["score_total"],
                    score_proximidad=s["score_proximidad"],
                    score_disponibilidad=s["score_disponibilidad"],
                    score_fidelizacion=s["score_fidelizacion"],
                    score_capacidad=s["score_capacidad"],
                    score_historico=s["score_historico"],
                    posicion_ranking=s["posicion_ranking"],
                    elegible=s["elegible"],
                    motivo_exclusion=s.get("motivo_exclusion"),
                )
                for s in elegibles
            ],
        ))

    return results


# ==================== Contacto ====================

@router.post("/contact/send", response_model=ContactSendResponse)
async def send_contact(
    request: ContactSendRequest,
    db: Session = Depends(get_db),
):
    """Envía contactos a los deliveries de la shortlist."""
    try:
        result = await send_contacts(
            db,
            request.support_request_id,
            request.canal,
            request.max_contactos,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return ContactSendResponse(**result)


# ==================== Webhook respuestas ====================

@router.post("/responses/webhook", response_model=ResponseClassified)
def receive_response(
    payload: ResponseWebhook,
    db: Session = Depends(get_db),
):
    """
    Recibe y clasifica respuestas de deliveries.

    Webhook para integración con WhatsApp/SMS.
    """
    result = process_response_webhook(
        db,
        external_message_id=payload.external_message_id,
        telefono=payload.telefono,
        texto=payload.texto,
        timestamp=payload.timestamp,
    )

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return ResponseClassified(**result)


# ==================== Asignaciones ====================

@router.post("/assignments/confirm")
def confirm_assignment(
    request: AssignmentConfirmRequest,
    db: Session = Depends(get_db),
):
    """Confirma asignaciones para deliveries seleccionados."""
    try:
        result = confirm_assignments(
            db,
            request.support_request_id,
            request.delivery_ids,
            request.punto_inicio,
            request.volumen_por_delivery,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"asignaciones_confirmadas": len(result), "detalle": result}
