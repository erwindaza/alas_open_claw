"""Router para carga de demanda y detección de sobrecarga."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import DemandCreate, DemandRead, OverloadInfo, OverloadListResponse
from app.services.demanda import (
    create_support_requests,
    detect_overload,
    load_demand_from_data,
    load_demand_from_excel,
)

router = APIRouter(prefix="/demand", tags=["Demanda"])


@router.post("/load")
def load_demand(
    records: list[DemandCreate],
    db: Session = Depends(get_db),
):
    """Carga datos de demanda por comuna desde JSON."""
    data = [r.model_dump() for r in records]
    for d in data:
        d["fecha"] = str(d["fecha"])
    result = load_demand_from_data(db, data)
    return result


@router.post("/load-excel")
async def load_demand_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Carga demanda desde archivo Excel/CSV."""
    content = await file.read()
    try:
        result = load_demand_from_excel(db, content, file.filename or "demand.xlsx")
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return result


@router.get("/overload/communes", response_model=OverloadListResponse)
def get_overloaded_communes(
    fecha: date = Query(..., description="Fecha de consulta"),
    comuna: Optional[str] = Query(None),
    auto_create_requests: bool = Query(False, description="Crear solicitudes de apoyo automáticamente"),
    db: Session = Depends(get_db),
):
    """Detecta comunas con sobrecarga para una fecha dada."""
    overloaded = detect_overload(db, fecha, comuna)

    if auto_create_requests and overloaded:
        create_support_requests(db, overloaded)

    return OverloadListResponse(
        total=len(overloaded),
        fecha=fecha,
        comunas_sobrecargadas=[
            OverloadInfo(
                comuna=o["comuna"],
                fecha=o["fecha"],
                volumen_paquetes=o["volumen_paquetes"],
                capacidad_oficial=o["capacidad_oficial"],
                necesidad_apoyo=o["necesidad_apoyo"],
                backlog=o["backlog"],
                prioridad_operativa=o["prioridad_operativa"],
                repartidores_necesarios=o["repartidores_necesarios"],
            )
            for o in overloaded
        ],
    )
