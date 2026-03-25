"""Router para dashboard operativo."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import DashboardSummary
from app.services.dashboard import get_dashboard_summary, get_delivery_performance

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    fecha: date = Query(..., description="Fecha del resumen"),
    db: Session = Depends(get_db),
):
    """Resumen operativo del dashboard para una fecha."""
    result = get_dashboard_summary(db, fecha)
    return DashboardSummary(**result)


@router.get("/performance")
def delivery_performance(
    db: Session = Depends(get_db),
):
    """Ranking de performance de deliveries."""
    return get_delivery_performance(db)
