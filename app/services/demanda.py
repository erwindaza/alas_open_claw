"""Módulo de detección de sobrecarga y demanda por comuna."""

import math
from datetime import date
from io import BytesIO
from typing import Optional

import pandas as pd
import structlog
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import CommuneDemand, PrioridadOperativa, SupportRequest, EstadoSolicitud

logger = structlog.get_logger(__name__)
settings = get_settings()


def load_demand_from_data(
    db: Session,
    records: list[dict],
) -> dict:
    """
    Carga datos de demanda por comuna desde una lista de diccionarios.

    Returns:
        Estadísticas de carga.
    """
    stats = {"total": len(records), "cargados": 0, "errores": 0, "detalle_errores": []}

    for i, record in enumerate(records):
        try:
            fecha = record["fecha"]
            if isinstance(fecha, str):
                fecha = date.fromisoformat(fecha)

            comuna = record["comuna"].strip()
            volumen = int(record["volumen_paquetes"])
            capacidad = int(record["capacidad_delivery_oficial"])
            backlog = int(record.get("backlog", 0))
            prioridad = record.get("prioridad_operativa", "media")

            # Calcular necesidad de apoyo
            necesidad_apoyo = max(0, volumen - capacidad + backlog)

            # Upsert
            existing = db.query(CommuneDemand).filter(
                CommuneDemand.fecha == fecha,
                CommuneDemand.comuna == comuna,
            ).first()

            if existing:
                existing.volumen_paquetes = volumen
                existing.capacidad_delivery_oficial = capacidad
                existing.backlog = backlog
                existing.prioridad_operativa = PrioridadOperativa(prioridad.lower())
                existing.necesidad_apoyo = necesidad_apoyo
            else:
                demand = CommuneDemand(
                    fecha=fecha,
                    comuna=comuna,
                    volumen_paquetes=volumen,
                    capacidad_delivery_oficial=capacidad,
                    backlog=backlog,
                    prioridad_operativa=PrioridadOperativa(prioridad.lower()),
                    necesidad_apoyo=necesidad_apoyo,
                )
                db.add(demand)

            stats["cargados"] += 1

        except Exception as e:
            stats["errores"] += 1
            stats["detalle_errores"].append({"fila": i + 1, "error": str(e)})
            logger.warning("Error cargando demanda", fila=i + 1, error=str(e))

    db.commit()
    logger.info("Demanda cargada", cargados=stats["cargados"], errores=stats["errores"])
    return stats


def load_demand_from_excel(db: Session, file_content: bytes, filename: str = "demand.xlsx") -> dict:
    """Carga demanda desde archivo Excel/CSV."""
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(BytesIO(file_content))
        else:
            df = pd.read_excel(BytesIO(file_content), engine="openpyxl")
    except Exception as e:
        raise ValueError(f"No se pudo leer el archivo: {e}")

    records = df.to_dict("records")
    return load_demand_from_data(db, records)


def detect_overload(
    db: Session,
    fecha: date,
    comuna: Optional[str] = None,
) -> list[dict]:
    """
    Detecta comunas con sobrecarga.

    Returns:
        Lista de comunas sobrecargadas con su info.
    """
    query = db.query(CommuneDemand).filter(CommuneDemand.fecha == fecha)
    if comuna:
        query = query.filter(CommuneDemand.comuna == comuna)

    demands = query.all()
    overloaded = []

    # Ordenar por prioridad: critica > alta > media > baja
    priority_order = {"critica": 0, "alta": 1, "media": 2, "baja": 3}

    for d in demands:
        necesidad = max(0, d.volumen_paquetes - d.capacidad_delivery_oficial + (d.backlog or 0))
        if necesidad > 0:
            cap_promedio = settings.CAPACIDAD_PROMEDIO_POR_DELIVERY
            repartidores_necesarios = math.ceil(necesidad / cap_promedio)

            overloaded.append({
                "demand_id": d.id,
                "comuna": d.comuna,
                "fecha": d.fecha,
                "volumen_paquetes": d.volumen_paquetes,
                "capacidad_oficial": d.capacidad_delivery_oficial,
                "necesidad_apoyo": necesidad,
                "backlog": d.backlog or 0,
                "prioridad_operativa": d.prioridad_operativa.value if d.prioridad_operativa else "media",
                "repartidores_necesarios": repartidores_necesarios,
            })

    # Ordenar por prioridad
    overloaded.sort(key=lambda x: (priority_order.get(x["prioridad_operativa"], 2), -x["necesidad_apoyo"]))

    logger.info(
        "Detección de sobrecarga",
        fecha=str(fecha),
        comunas_sobrecargadas=len(overloaded),
    )
    return overloaded


def create_support_requests(db: Session, overloaded: list[dict]) -> list[SupportRequest]:
    """
    Crea solicitudes de apoyo para comunas sobrecargadas.

    Returns:
        Lista de SupportRequest creados.
    """
    requests = []

    for info in overloaded:
        # Verificar si ya existe
        existing = db.query(SupportRequest).filter(
            SupportRequest.comuna == info["comuna"],
            SupportRequest.fecha == info["fecha"],
            SupportRequest.estado.notin_([EstadoSolicitud.CERRADA, EstadoSolicitud.NO_CUBIERTA]),
        ).first()

        if existing:
            existing.necesidad_apoyo = info["necesidad_apoyo"]
            existing.repartidores_necesarios = info["repartidores_necesarios"]
            requests.append(existing)
        else:
            sr = SupportRequest(
                demand_id=info["demand_id"],
                comuna=info["comuna"],
                fecha=info["fecha"],
                necesidad_apoyo=info["necesidad_apoyo"],
                repartidores_necesarios=info["repartidores_necesarios"],
                estado=EstadoSolicitud.CREADA,
            )
            db.add(sr)
            requests.append(sr)

    db.commit()

    # Refresh para obtener IDs
    for sr in requests:
        db.refresh(sr)

    logger.info("Solicitudes de apoyo creadas/actualizadas", total=len(requests))
    return requests
