"""Router para gestión de deliveries y carga de Excel."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Delivery, EstadoDelivery
from app.schemas import DeliveryListResponse, DeliveryRead, ExcelImportResult
from app.services.ingesta import process_and_import_deliveries

router = APIRouter(prefix="/deliveries", tags=["Deliveries"])


@router.post("/import-excel", response_model=ExcelImportResult)
async def import_excel(
    file: UploadFile = File(..., description="Archivo Excel/CSV con datos de deliveries"),
    db: Session = Depends(get_db),
):
    """
    Importa deliveries desde un archivo Excel o CSV.

    Normaliza datos, valida campos obligatorios, deduplica y persiste.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Archivo sin nombre")

    allowed_extensions = (".xlsx", ".xls", ".csv")
    if not any(file.filename.lower().endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Formato no soportado. Use: {allowed_extensions}",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Archivo vacío")

    try:
        result = process_and_import_deliveries(db, content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return ExcelImportResult(**result)


@router.get("", response_model=DeliveryListResponse)
def list_deliveries(
    estado: Optional[str] = Query(None, description="Filtrar por estado"),
    comuna: Optional[str] = Query(None, description="Filtrar por comuna"),
    disponible_hoy: Optional[bool] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Lista deliveries con filtros opcionales."""
    query = db.query(Delivery)

    if estado:
        try:
            query = query.filter(Delivery.estado == EstadoDelivery(estado))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Estado inválido: {estado}")

    if comuna:
        query = query.filter(Delivery.comuna_residencia.ilike(f"%{comuna}%"))

    if disponible_hoy is not None:
        query = query.filter(Delivery.disponibilidad_hoy == disponible_hoy)

    total = query.count()
    deliveries = query.offset(offset).limit(limit).all()

    return DeliveryListResponse(
        total=total,
        deliveries=[DeliveryRead.model_validate(d) for d in deliveries],
    )


@router.get("/{delivery_id}", response_model=DeliveryRead)
def get_delivery(delivery_id: int, db: Session = Depends(get_db)):
    """Obtiene detalle de un delivery."""
    delivery = db.query(Delivery).get(delivery_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery no encontrado")
    return DeliveryRead.model_validate(delivery)
