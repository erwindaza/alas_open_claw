"""Módulo de ingesta y normalización de Excel de deliveries."""

import json
import re
from datetime import datetime
from io import BytesIO
from typing import Any

import pandas as pd
import phonenumbers
import structlog
from sqlalchemy.orm import Session

from app.models import Delivery, EstadoDelivery

logger = structlog.get_logger(__name__)

# Mapeo de columnas esperadas → variantes comunes
COLUMN_ALIASES = {
    "delivery_id": ["delivery_id", "id_delivery", "id_repartidor", "rut", "codigo"],
    "nombre": ["nombre", "name", "nombre_completo", "repartidor"],
    "telefono": ["telefono", "phone", "celular", "mobile", "fono", "tel"],
    "comuna_residencia": ["comuna_residencia", "comuna", "commune", "ciudad"],
    "comunas_cobertura": ["comunas_cobertura", "cobertura", "comunas", "zonas_cobertura"],
    "vehiculo": ["vehiculo", "vehicle", "tipo_vehiculo", "transporte"],
    "capacidad_paquetes_dia": ["capacidad_paquetes_dia", "capacidad", "cap_diaria", "paquetes_dia"],
    "fidelizacion_score": ["fidelizacion_score", "fidelizacion", "score", "puntaje"],
    "disponibilidad_hoy": ["disponibilidad_hoy", "disp_hoy", "hoy"],
    "disponibilidad_manana": ["disponibilidad_manana", "disp_manana", "manana"],
    "horario_disponible": ["horario_disponible", "horario", "franja", "turno"],
    "estado": ["estado", "status", "estado_operativo"],
    "ultima_participacion": ["ultima_participacion", "ult_participacion", "last_date"],
    "tasa_aceptacion": ["tasa_aceptacion", "aceptacion", "acceptance_rate"],
    "observaciones": ["observaciones", "notas", "comentarios", "obs"],
}

REQUIRED_COLUMNS = {"delivery_id", "nombre", "telefono", "comuna_residencia"}


def _normalize_column_name(col: str) -> str:
    """Normaliza nombre de columna a snake_case limpio."""
    col = col.strip().lower()
    col = re.sub(r"[^a-z0-9áéíóúñü_]", "_", col)
    col = re.sub(r"_+", "_", col).strip("_")
    # Quitar acentos
    replacements = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n", "ü": "u"}
    for acc, repl in replacements.items():
        col = col.replace(acc, repl)
    return col


def _resolve_columns(df: pd.DataFrame) -> dict[str, str]:
    """Mapea columnas del Excel a las columnas esperadas."""
    normalized = {_normalize_column_name(c): c for c in df.columns}
    mapping = {}

    for target_col, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            norm_alias = _normalize_column_name(alias)
            if norm_alias in normalized:
                mapping[target_col] = normalized[norm_alias]
                break

    return mapping


def _normalize_comuna(comuna: str) -> str:
    """Normaliza nombre de comuna."""
    if not isinstance(comuna, str):
        return ""
    comuna = comuna.strip().lower()
    # Quitar acentos
    replacements = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n"}
    for acc, repl in replacements.items():
        comuna = comuna.replace(acc, repl)
    return comuna.title()


def _normalize_phone(phone: Any, default_country: str = "CL") -> str | None:
    """Normaliza teléfono a formato E.164."""
    if pd.isna(phone):
        return None
    phone_str = str(phone).strip().replace(" ", "").replace("-", "").replace(".", "")

    # Limpiar posibles formatos
    phone_str = re.sub(r"[^\d+]", "", phone_str)

    if not phone_str:
        return None

    if not phone_str.startswith("+"):
        if phone_str.startswith("56"):
            phone_str = f"+{phone_str}"
        elif phone_str.startswith("9") and len(phone_str) == 9:
            phone_str = f"+56{phone_str}"
        else:
            phone_str = f"+56{phone_str}"

    try:
        parsed = phonenumbers.parse(phone_str, default_country)
        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        pass

    return phone_str  # Retornar como está si no se pudo parsear


def _parse_comunas_cobertura(value: Any) -> list[str]:
    """Parsea comunas de cobertura desde string CSV o lista."""
    if pd.isna(value) or value is None:
        return []
    if isinstance(value, list):
        return [_normalize_comuna(c) for c in value if c]
    value_str = str(value).strip()
    if not value_str:
        return []
    # Intentar como JSON
    try:
        parsed = json.loads(value_str)
        if isinstance(parsed, list):
            return [_normalize_comuna(c) for c in parsed if c]
    except (json.JSONDecodeError, TypeError):
        pass
    # Separar por comas o punto y coma
    separators = re.split(r"[,;|/]", value_str)
    return [_normalize_comuna(s) for s in separators if s.strip()]


def _parse_boolean(value: Any) -> bool:
    """Convierte varios formatos a booleano."""
    if pd.isna(value) or value is None:
        return False
    if isinstance(value, bool):
        return value
    val_str = str(value).strip().lower()
    return val_str in ("true", "1", "si", "sí", "yes", "verdadero", "v", "t")


def _parse_estado(value: Any) -> EstadoDelivery:
    """Parsea estado del repartidor."""
    if pd.isna(value) or value is None:
        return EstadoDelivery.ACTIVO
    val_str = str(value).strip().lower()
    mapping = {
        "activo": EstadoDelivery.ACTIVO,
        "active": EstadoDelivery.ACTIVO,
        "inactivo": EstadoDelivery.INACTIVO,
        "inactive": EstadoDelivery.INACTIVO,
        "bloqueado": EstadoDelivery.BLOQUEADO,
        "blocked": EstadoDelivery.BLOQUEADO,
    }
    return mapping.get(val_str, EstadoDelivery.ACTIVO)


def read_excel_deliveries(file_content: bytes, filename: str = "upload.xlsx") -> pd.DataFrame:
    """Lee un archivo Excel y retorna DataFrame con columnas mapeadas."""
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(BytesIO(file_content))
        else:
            df = pd.read_excel(BytesIO(file_content), engine="openpyxl")
    except Exception as e:
        logger.error("Error leyendo archivo", filename=filename, error=str(e))
        raise ValueError(f"No se pudo leer el archivo: {e}")

    if df.empty:
        raise ValueError("El archivo está vacío.")

    logger.info("Excel leído", filas=len(df), columnas=list(df.columns))
    return df


def process_and_import_deliveries(
    db: Session,
    file_content: bytes,
    filename: str = "upload.xlsx",
) -> dict:
    """
    Proceso completo de importación de deliveries desde Excel.

    Returns:
        Dict con estadísticas de importación.
    """
    df = read_excel_deliveries(file_content, filename)
    col_map = _resolve_columns(df)

    # Validar columnas requeridas
    missing = REQUIRED_COLUMNS - set(col_map.keys())
    if missing:
        raise ValueError(f"Columnas obligatorias faltantes: {missing}. Columnas encontradas: {list(df.columns)}")

    stats = {
        "total_filas": len(df),
        "importados": 0,
        "errores": 0,
        "duplicados": 0,
        "detalle_errores": [],
    }

    for idx, row in df.iterrows():
        row_num = idx + 2  # +2 porque idx arranca en 0 y la fila 1 es el header
        try:
            # Extraer valores mapeados
            delivery_id = str(row[col_map["delivery_id"]]).strip()
            nombre = str(row[col_map["nombre"]]).strip()
            telefono_raw = row[col_map["telefono"]]
            comuna_residencia_raw = row[col_map["comuna_residencia"]]

            # Validaciones básicas
            if not delivery_id or pd.isna(row[col_map["delivery_id"]]):
                raise ValueError("delivery_id vacío")
            if not nombre or pd.isna(row[col_map["nombre"]]):
                raise ValueError("nombre vacío")

            # Normalizar
            telefono = _normalize_phone(telefono_raw)
            if not telefono:
                raise ValueError(f"Teléfono inválido: {telefono_raw}")

            comuna_residencia = _normalize_comuna(str(comuna_residencia_raw))
            if not comuna_residencia:
                raise ValueError(f"Comuna vacía")

            # Campos opcionales
            comunas_cobertura = _parse_comunas_cobertura(
                row.get(col_map.get("comunas_cobertura", ""), None)
            ) if "comunas_cobertura" in col_map else []

            vehiculo = str(row.get(col_map.get("vehiculo", ""), "")).strip() or None
            if vehiculo and pd.isna(row.get(col_map.get("vehiculo", ""), None)):
                vehiculo = None

            capacidad = None
            if "capacidad_paquetes_dia" in col_map:
                cap_raw = row.get(col_map["capacidad_paquetes_dia"], None)
                if not pd.isna(cap_raw):
                    try:
                        capacidad = int(float(cap_raw))
                    except (ValueError, TypeError):
                        capacidad = None

            fidelizacion = 0.5
            if "fidelizacion_score" in col_map:
                fid_raw = row.get(col_map["fidelizacion_score"], None)
                if not pd.isna(fid_raw):
                    try:
                        fidelizacion = float(fid_raw)
                        fidelizacion = max(0.0, min(1.0, fidelizacion))
                    except (ValueError, TypeError):
                        fidelizacion = 0.5

            disponibilidad_hoy = False
            if "disponibilidad_hoy" in col_map:
                disponibilidad_hoy = _parse_boolean(row.get(col_map["disponibilidad_hoy"], False))

            disponibilidad_manana = False
            if "disponibilidad_manana" in col_map:
                disponibilidad_manana = _parse_boolean(row.get(col_map["disponibilidad_manana"], False))

            horario = None
            if "horario_disponible" in col_map:
                h_raw = row.get(col_map["horario_disponible"], None)
                if not pd.isna(h_raw):
                    horario = str(h_raw).strip() or None

            estado = EstadoDelivery.ACTIVO
            if "estado" in col_map:
                estado = _parse_estado(row.get(col_map["estado"], None))

            tasa_aceptacion = 0.0
            if "tasa_aceptacion" in col_map:
                ta_raw = row.get(col_map["tasa_aceptacion"], None)
                if not pd.isna(ta_raw):
                    try:
                        tasa_aceptacion = float(ta_raw)
                        tasa_aceptacion = max(0.0, min(1.0, tasa_aceptacion))
                    except (ValueError, TypeError):
                        tasa_aceptacion = 0.0

            observaciones = None
            if "observaciones" in col_map:
                obs_raw = row.get(col_map["observaciones"], None)
                if not pd.isna(obs_raw):
                    observaciones = str(obs_raw).strip() or None

            # Verificar duplicados
            existing = db.query(Delivery).filter(
                (Delivery.delivery_id == delivery_id) | (Delivery.telefono == telefono)
            ).first()

            if existing:
                # Actualizar registro existente
                existing.nombre = nombre
                existing.telefono = telefono
                existing.comuna_residencia = comuna_residencia
                existing.comunas_cobertura = json.dumps(comunas_cobertura) if comunas_cobertura else None
                existing.vehiculo = vehiculo
                existing.capacidad_paquetes_dia = capacidad
                existing.fidelizacion_score = fidelizacion
                existing.disponibilidad_hoy = disponibilidad_hoy
                existing.disponibilidad_manana = disponibilidad_manana
                existing.horario_disponible = horario
                existing.estado = estado
                existing.tasa_aceptacion = tasa_aceptacion
                existing.observaciones = observaciones
                existing.updated_at = datetime.utcnow()
                stats["duplicados"] += 1
            else:
                # Crear nuevo
                delivery = Delivery(
                    delivery_id=delivery_id,
                    nombre=nombre,
                    telefono=telefono,
                    comuna_residencia=comuna_residencia,
                    comunas_cobertura=json.dumps(comunas_cobertura) if comunas_cobertura else None,
                    vehiculo=vehiculo,
                    capacidad_paquetes_dia=capacidad,
                    fidelizacion_score=fidelizacion,
                    disponibilidad_hoy=disponibilidad_hoy,
                    disponibilidad_manana=disponibilidad_manana,
                    horario_disponible=horario,
                    estado=estado,
                    tasa_aceptacion=tasa_aceptacion,
                    observaciones=observaciones,
                )
                db.add(delivery)
                stats["importados"] += 1

        except Exception as e:
            stats["errores"] += 1
            stats["detalle_errores"].append({
                "fila": row_num,
                "error": str(e),
            })
            logger.warning("Error procesando fila", fila=row_num, error=str(e))

    try:
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error("Error al guardar en DB", error=str(e))
        raise ValueError(f"Error guardando en base de datos: {e}")

    logger.info(
        "Importación completada",
        importados=stats["importados"],
        duplicados=stats["duplicados"],
        errores=stats["errores"],
    )
    return stats
