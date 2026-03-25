"""Módulo de contacto automático: WhatsApp, SMS, llamadas."""

import re
from datetime import datetime
from typing import Optional

import httpx
import structlog
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    Assignment,
    CanalContacto,
    ContactAttempt,
    Delivery,
    DeliveryResponse,
    EstadoAsignacion,
    EstadoContacto,
    EstadoSolicitud,
    LabelRespuesta,
    SupportRequest,
)
from app.services.matching import get_shortlist

logger = structlog.get_logger(__name__)
settings = get_settings()

# ==================== Templates de mensajes ====================

MESSAGE_TEMPLATES = {
    "initial_contact": (
        "Hola {nombre}, tenemos apoyo logístico disponible para entregas "
        "en {comuna} hoy en horario {horario}. ¿Tienes disponibilidad? "
        "Responde SI o NO."
    ),
    "positive_followup": (
        "Perfecto {nombre}. Indica cuánta capacidad estimas cubrir hoy "
        "y desde qué horario puedes iniciar."
    ),
    "preselection_confirmation": (
        "Gracias {nombre}. Quedas preseleccionado para apoyo en {comuna}. "
        "En breve te confirmamos volumen y punto de inicio."
    ),
    "final_assignment": (
        "Asignación confirmada para {comuna}. "
        "Punto de inicio: {punto_inicio}. "
        "Volumen estimado: {volumen}. "
        "Horario: {horario}."
    ),
    "negative_ack": (
        "Entendido {nombre}, gracias por responder. "
        "Quedas considerado para futuras oportunidades."
    ),
}


def _render_message(template_key: str, **kwargs) -> str:
    """Renderiza un template de mensaje con las variables dadas."""
    template = MESSAGE_TEMPLATES.get(template_key, "")
    # Defaults para campos opcionales
    kwargs.setdefault("horario", "08:00-18:00")
    kwargs.setdefault("punto_inicio", "Por confirmar")
    kwargs.setdefault("volumen", "Por confirmar")
    return template.format(**kwargs)


# ==================== Envío de mensajes ====================

async def _send_whatsapp(telefono: str, mensaje: str) -> dict:
    """Envía mensaje por WhatsApp API."""
    if not settings.WHATSAPP_API_URL or not settings.WHATSAPP_API_TOKEN:
        logger.warning("WhatsApp API no configurada, simulando envío")
        return {
            "success": True,
            "simulated": True,
            "external_id": f"sim_wa_{datetime.utcnow().timestamp()}",
        }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                settings.WHATSAPP_API_URL,
                json={
                    "messaging_product": "whatsapp",
                    "to": telefono,
                    "type": "text",
                    "text": {"body": mensaje},
                },
                headers={
                    "Authorization": f"Bearer {settings.WHATSAPP_API_TOKEN}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()
            return {
                "success": True,
                "simulated": False,
                "external_id": data.get("messages", [{}])[0].get("id", ""),
            }
        except Exception as e:
            logger.error("Error enviando WhatsApp", telefono=telefono, error=str(e))
            return {"success": False, "simulated": False, "error": str(e)}


async def _send_sms(telefono: str, mensaje: str) -> dict:
    """Envía SMS via Twilio u otro gateway."""
    if not settings.TWILIO_ACCOUNT_SID:
        logger.warning("SMS gateway no configurado, simulando envío")
        return {
            "success": True,
            "simulated": True,
            "external_id": f"sim_sms_{datetime.utcnow().timestamp()}",
        }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json",
                data={
                    "From": settings.TWILIO_FROM_NUMBER,
                    "To": telefono,
                    "Body": mensaje,
                },
                auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()
            return {
                "success": True,
                "simulated": False,
                "external_id": data.get("sid", ""),
            }
        except Exception as e:
            logger.error("Error enviando SMS", telefono=telefono, error=str(e))
            return {"success": False, "simulated": False, "error": str(e)}


CHANNEL_SENDERS = {
    "whatsapp": _send_whatsapp,
    "sms": _send_sms,
}


# ==================== Envío masivo ====================

async def send_contacts(
    db: Session,
    support_request_id: int,
    canal: str = "whatsapp",
    max_contactos: Optional[int] = None,
) -> dict:
    """
    Envía contactos a los deliveries de la shortlist.

    Returns:
        Estadísticas del envío.
    """
    support_request = db.query(SupportRequest).get(support_request_id)
    if not support_request:
        raise ValueError(f"Solicitud de apoyo {support_request_id} no encontrada")

    shortlist = get_shortlist(db, support_request_id, max_candidates=max_contactos)

    if not shortlist:
        return {
            "total_enviados": 0,
            "total_fallidos": 0,
            "detalles": [],
            "mensaje": "No hay deliveries elegibles para contactar.",
        }

    sender = CHANNEL_SENDERS.get(canal)
    if not sender:
        raise ValueError(f"Canal no soportado: {canal}")

    results = []
    enviados = 0
    fallidos = 0

    for candidate in shortlist:
        delivery = db.query(Delivery).get(candidate["delivery_id"])
        if not delivery:
            continue

        # Renderizar mensaje
        mensaje = _render_message(
            "initial_contact",
            nombre=delivery.nombre,
            comuna=support_request.comuna,
            horario=delivery.horario_disponible or "08:00-18:00",
        )

        # Registrar intento de contacto
        contact = ContactAttempt(
            delivery_id=delivery.id,
            support_request_id=support_request_id,
            canal=CanalContacto(canal),
            mensaje=mensaje,
            estado=EstadoContacto.PENDIENTE,
        )
        db.add(contact)
        db.flush()

        # Enviar
        send_result = await sender(delivery.telefono, mensaje)

        if send_result["success"]:
            contact.estado = EstadoContacto.ENVIADO
            contact.enviado_at = datetime.utcnow()
            contact.external_message_id = send_result.get("external_id")
            enviados += 1
        else:
            contact.estado = EstadoContacto.FALLIDO
            fallidos += 1

        results.append({
            "delivery_id": delivery.id,
            "nombre": delivery.nombre,
            "telefono": delivery.telefono,
            "canal": canal,
            "estado": contact.estado.value,
            "simulated": send_result.get("simulated", False),
            "external_id": send_result.get("external_id"),
            "error": send_result.get("error"),
        })

    db.commit()

    logger.info(
        "Contactos enviados",
        support_request_id=support_request_id,
        enviados=enviados,
        fallidos=fallidos,
    )

    return {
        "total_enviados": enviados,
        "total_fallidos": fallidos,
        "detalles": results,
    }


# ==================== Interpretación de respuestas ====================

def classify_response(text: str) -> dict:
    """
    Clasifica la respuesta textual del delivery.

    Returns:
        Dict con label, condiciones, capacidad_ofrecida, horario_ofrecido.
    """
    text_lower = text.strip().lower()

    result = {
        "label": LabelRespuesta.SIN_RESPUESTA.value,
        "capacidad_ofrecida": None,
        "horario_ofrecido": None,
        "condiciones": None,
        "confianza": 0.0,
    }

    # Patrones de rechazo
    rejection_patterns = [
        r"^no$", r"^no\s", r"hoy no", r"no puedo", r"no tengo",
        r"no estoy", r"paso", r"imposible", r"no me es posible",
        r"no disponi", r"ocupado",
    ]
    for pattern in rejection_patterns:
        if re.search(pattern, text_lower):
            result["label"] = LabelRespuesta.RECHAZA.value
            result["confianza"] = 0.9
            return result

    # Patrones de aceptación pura
    acceptance_patterns = [
        r"^si$", r"^sí$", r"^si\s", r"^sí\s",
        r"dale", r"listo", r"vamos", r"claro",
        r"disponible", r"cuenten conmigo", r"puedo",
        r"^ok$", r"^okey$", r"^bueno$",
    ]
    for pattern in acceptance_patterns:
        if re.search(pattern, text_lower):
            result["label"] = LabelRespuesta.ACEPTA.value
            result["confianza"] = 0.85
            break

    # Patrones condicionales (si acepta pero con condiciones)
    conditional_patterns = [
        r"si\s*pero", r"sí\s*pero", r"solo\s*si", r"depende",
        r"desde\s*las?\s*(\d+)", r"solamente\s*en", r"nomas\s*en",
        r"solo\s*en", r"pero\s*desde",
    ]
    for pattern in conditional_patterns:
        match = re.search(pattern, text_lower)
        if match:
            result["label"] = LabelRespuesta.CONDICIONAL.value
            result["condiciones"] = text.strip()
            result["confianza"] = 0.8

            # Extraer horario si se menciona
            hora_match = re.search(r"(\d{1,2})[:\s]?(\d{2})?\s*(hrs?|am|pm)?", text_lower)
            if hora_match:
                result["horario_ofrecido"] = hora_match.group(0).strip()

            break

    # Si aún no se clasificó, buscar señales más débiles
    if result["label"] == LabelRespuesta.SIN_RESPUESTA.value:
        # Buscar números que podrían ser capacidad
        cap_match = re.search(r"(\d+)\s*(paquetes?|bultos?|envíos?|pedidos?)", text_lower)
        if cap_match:
            result["capacidad_ofrecida"] = int(cap_match.group(1))
            result["label"] = LabelRespuesta.ACEPTA.value
            result["confianza"] = 0.7

    # Fallback
    if result["label"] == LabelRespuesta.SIN_RESPUESTA.value and text.strip():
        result["label"] = LabelRespuesta.CONDICIONAL.value
        result["condiciones"] = text.strip()
        result["confianza"] = 0.4

    return result


def process_response_webhook(
    db: Session,
    external_message_id: Optional[str],
    telefono: Optional[str],
    texto: str,
    timestamp: Optional[datetime] = None,
) -> dict:
    """
    Procesa una respuesta recibida por webhook.

    Busca el contact_attempt asociado y clasifica la respuesta.
    """
    # Buscar el intento de contacto
    contact = None

    if external_message_id:
        contact = db.query(ContactAttempt).filter(
            ContactAttempt.external_message_id == external_message_id
        ).first()

    if not contact and telefono:
        # Buscar por teléfono el contacto más reciente
        delivery = db.query(Delivery).filter(Delivery.telefono == telefono).first()
        if delivery:
            contact = db.query(ContactAttempt).filter(
                ContactAttempt.delivery_id == delivery.id,
                ContactAttempt.estado.in_([EstadoContacto.ENVIADO, EstadoContacto.ENTREGADO]),
            ).order_by(ContactAttempt.created_at.desc()).first()

    if not contact:
        logger.warning(
            "No se encontró contacto para respuesta",
            external_id=external_message_id,
            telefono=telefono,
        )
        return {"error": "No se encontró el contacto asociado"}

    # Clasificar respuesta
    classification = classify_response(texto)

    # Registrar respuesta
    response = DeliveryResponse(
        contact_attempt_id=contact.id,
        delivery_id=contact.delivery_id,
        texto_respuesta=texto,
        label=LabelRespuesta(classification["label"]),
        capacidad_ofrecida=classification["capacidad_ofrecida"],
        horario_ofrecido=classification["horario_ofrecido"],
        condiciones=classification["condiciones"],
        confianza_clasificacion=classification["confianza"],
        received_at=timestamp or datetime.utcnow(),
    )
    db.add(response)

    # Actualizar estado del contacto
    contact.estado = EstadoContacto.RESPONDIDO
    db.commit()

    delivery = db.query(Delivery).get(contact.delivery_id)

    return {
        "delivery_id": contact.delivery_id,
        "nombre": delivery.nombre if delivery else "Desconocido",
        "texto_original": texto,
        "label": classification["label"],
        "capacidad_ofrecida": classification["capacidad_ofrecida"],
        "horario_ofrecido": classification["horario_ofrecido"],
        "condiciones": classification["condiciones"],
        "confianza": classification["confianza"],
    }


# ==================== Asignaciones ====================

def confirm_assignments(
    db: Session,
    support_request_id: int,
    delivery_ids: list[int],
    punto_inicio: Optional[str] = None,
    volumen_por_delivery: Optional[int] = None,
) -> list[dict]:
    """Confirma asignaciones para los deliveries seleccionados."""
    support_request = db.query(SupportRequest).get(support_request_id)
    if not support_request:
        raise ValueError(f"Solicitud {support_request_id} no encontrada")

    assignments = []

    for delivery_id in delivery_ids:
        delivery = db.query(Delivery).get(delivery_id)
        if not delivery:
            logger.warning("Delivery no encontrado", delivery_id=delivery_id)
            continue

        # Verificar si ya tiene asignación activa
        existing = db.query(Assignment).filter(
            Assignment.support_request_id == support_request_id,
            Assignment.delivery_id == delivery_id,
            Assignment.estado.notin_([EstadoAsignacion.CANCELADO, EstadoAsignacion.COMPLETADO]),
        ).first()

        if existing:
            existing.estado = EstadoAsignacion.CONFIRMADO
            existing.punto_inicio = punto_inicio
            existing.volumen_asignado = volumen_por_delivery
            assignment = existing
        else:
            assignment = Assignment(
                support_request_id=support_request_id,
                delivery_id=delivery_id,
                comuna=support_request.comuna,
                fecha=support_request.fecha,
                volumen_asignado=volumen_por_delivery,
                punto_inicio=punto_inicio,
                horario_inicio=delivery.horario_disponible,
                estado=EstadoAsignacion.CONFIRMADO,
            )
            db.add(assignment)

        assignments.append({
            "delivery_id": delivery_id,
            "nombre": delivery.nombre,
            "comuna": support_request.comuna,
            "estado": EstadoAsignacion.CONFIRMADO.value,
        })

        # Enviar mensaje de asignación (sincrono simplificado)
        logger.info(
            "Asignación confirmada",
            delivery=delivery.nombre,
            comuna=support_request.comuna,
        )

    # Actualizar estado de la solicitud
    total_necesarios = support_request.repartidores_necesarios
    total_asignados = len(assignments)
    if total_asignados >= total_necesarios:
        support_request.estado = EstadoSolicitud.CUBIERTA
    elif total_asignados > 0:
        support_request.estado = EstadoSolicitud.PARCIALMENTE_CUBIERTA

    db.commit()

    return assignments
