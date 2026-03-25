---
name: ingesta_excel
description: Procesa archivos Excel/CSV de repartidores third-party, normaliza datos y los importa al sistema.
user-invocable: true
---

# Ingesta de Excel de Repartidores

Cuando el usuario envíe un archivo Excel o CSV con datos de repartidores third-party, procesa el archivo usando la API del backend.

## Flujo

1. Recibe el archivo Excel/CSV del usuario.
2. Envía el archivo al endpoint `POST /api/v1/deliveries/import-excel`.
3. Interpreta el resultado y reporta al usuario.

## Formato esperado del Excel

Columnas mínimas obligatorias:
- `delivery_id` — Identificador único del repartidor
- `nombre` — Nombre completo
- `telefono` — Teléfono (se normaliza automáticamente a +56XXXXXXXXX)
- `comuna_residencia` — Comuna donde reside

Columnas opcionales:
- `comunas_cobertura` — Comunas que puede cubrir (separadas por coma)
- `vehiculo` — Tipo de vehículo (moto, auto, bicicleta, furgón)
- `capacidad_paquetes_dia` — Capacidad diaria estimada
- `fidelizacion_score` — Score de 0 a 1
- `disponibilidad_hoy` — Si/No
- `disponibilidad_manana` — Si/No
- `horario_disponible` — Franja horaria (ej: "08:00-14:00")
- `estado` — activo/inactivo/bloqueado
- `tasa_aceptacion` — Porcentaje histórico de aceptación (0-1)
- `observaciones` — Notas operativas

## Reporte de resultado

Después de la importación, informa:
```
📤 IMPORTACIÓN COMPLETADA
━━━━━━━━━━━━━━━━━━━━━
Total filas: {total}
✅ Importados: {importados}
🔄 Actualizados (duplicados): {duplicados}
❌ Errores: {errores}

{Si hay errores, listar las filas con error y el motivo}
```

## Validaciones automáticas

- Teléfonos se normalizan a formato internacional (+56...)
- Comunas se normalizan (sin acentos, capitalización estándar)
- Se deduplican por delivery_id y teléfono
- Campos booleanos aceptan: si/sí/true/1/yes/verdadero

---

## Extensiones Pendientes

<!-- TODO: Agregar aquí nuevas funcionalidades para esta skill -->
<!-- Ejemplos de extensiones posibles:
- Soporte para Google Sheets como fuente de datos
- Validación cruzada contra base de datos externa
- Ingesta automática por horario (cron)
- Soporte para archivos compartidos por WhatsApp
- Mapeo dinámico de columnas con IA
-->
