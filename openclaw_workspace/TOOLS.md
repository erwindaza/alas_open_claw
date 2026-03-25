# TOOLS — Herramientas del Agente Logístico

## API Backend (FastAPI)

El backend corre en el mismo servidor GCP. Base URL: `http://localhost:8000/api/v1`

### Endpoints disponibles:

| Endpoint | Método | Descripción |
|---|---|---|
| `/deliveries/import-excel` | POST | Importar repartidores desde Excel/CSV |
| `/deliveries` | GET | Listar repartidores con filtros |
| `/deliveries/{id}` | GET | Detalle de un repartidor |
| `/demand/load` | POST | Cargar demanda por comuna (JSON) |
| `/demand/load-excel` | POST | Cargar demanda desde Excel |
| `/demand/overload/communes` | GET | Detectar comunas sobrecargadas |
| `/matching/run` | POST | Ejecutar motor de matching |
| `/contact/send` | POST | Enviar contactos a deliveries |
| `/responses/webhook` | POST | Recibir respuestas de deliveries |
| `/assignments/confirm` | POST | Confirmar asignaciones |
| `/dashboard/summary` | GET | Resumen operativo del dashboard |
| `/dashboard/performance` | GET | Performance de deliveries |

## WhatsApp

- El canal de WhatsApp ya está configurado y conectado.
- Usa el endpoint `/contact/send` para enviar mensajes masivos.
- Las respuestas llegan por webhook a `/responses/webhook`.
- No enviar mensajes fuera de horario (07:00-18:00 CLT) salvo emergencia.

## Email

- Cuenta operativa: ddaza@alasxpress.com
- Usar para reportes formales, escalaciones, y resúmenes diarios.

## Archivos Excel

- Los archivos Excel de repartidores deben tener al mínimo: delivery_id, nombre, telefono, comuna_residencia.
- Los archivos de demanda deben tener: fecha, comuna, volumen_paquetes, capacidad_delivery_oficial.
- Formatos soportados: .xlsx, .xls, .csv

## Base de Datos

- PostgreSQL en localhost:5432, base: agente_logistico.
- No hacer consultas directas a la DB; usar siempre la API.

---

## Extensiones Pendientes

<!-- TODO: Agregar aquí nuevas herramientas o endpoints -->
<!-- Ejemplos:
- Integración con Google Maps API para distancias
- Integración con sistema de pagos
- Endpoint de tracking GPS
- Webhook de notificaciones push
- API de clima para ajustar capacidad
-->
