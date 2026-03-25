# Estado del Proyecto — Agente Logístico Alas Xpress

> Última actualización: 25 de marzo de 2026

## Resumen

Sistema de despacho logístico con agente AI (OpenClaw) en GCP VM, conectado a WhatsApp y email. Este repositorio contiene el código fuente de desarrollo y las plantillas del workspace de OpenClaw.

## Entorno

| Componente | Ubicación | Estado |
|---|---|---|
| OpenClaw (agente AI) | GCP VM | ✅ Corriendo |
| WhatsApp Business | GCP VM (OpenClaw) | ✅ Conectado |
| Email (ddaza@alasxpress.com) | GCP VM (OpenClaw) | ✅ Conectado |
| FastAPI Backend | GCP VM (por desplegar) | ⬜ Pendiente |
| PostgreSQL | GCP VM (por desplegar) | ⬜ Pendiente |
| Streamlit Dashboard | GCP VM (por desplegar) | ⬜ Pendiente |
| Conexión SSH al VM | Próxima rama | ⬜ Pendiente |

## Componentes del Código

### Backend FastAPI (`app/`)

| Archivo | Descripción | Estado |
|---|---|---|
| `config.py` | Settings con pydantic-settings, env vars | ✅ Completo |
| `database.py` | SQLAlchemy engine + session | ✅ Completo |
| `models.py` | 10 tablas, enums, relaciones, índices | ✅ Completo |
| `schemas.py` | Pydantic v2, validación teléfonos +56 | ✅ Completo |
| `main.py` | FastAPI app, CORS, routers, lifespan | ✅ Completo |
| `routers/deliveries.py` | CRUD + upload Excel | ✅ Completo |
| `routers/demand.py` | Carga demanda, detección sobrecarga | ✅ Completo |
| `routers/operations.py` | Matching, contacto, asignaciones | ✅ Completo |
| `routers/dashboard_router.py` | Summary, performance | ✅ Completo |
| `services/ingesta.py` | Procesamiento Excel, normalización | ✅ Completo |
| `services/demanda.py` | Fórmula sobrecarga, priorización | ✅ Completo |
| `services/matching.py` | Score híbrido, filtros elegibilidad | ✅ Completo |
| `services/contacto.py` | WhatsApp, clasificación respuestas | ✅ Completo |
| `services/dashboard.py` | Métricas, resumen operativo | ✅ Completo |

### Dashboard Streamlit (`dashboard/`)

| Archivo | Descripción | Estado |
|---|---|---|
| `app.py` | 6 vistas operativas con Plotly | ✅ Completo |

### OpenClaw Workspace (`openclaw_workspace/`)

> Estos son **plantillas** que se copian al VM vía SSH. No se ejecutan localmente.

| Archivo | Descripción | Estado |
|---|---|---|
| `SOUL.md` | Personalidad LogiClaw, templates WhatsApp, scoring | ✅ Completo |
| `AGENTS.md` | Flujo operativo 8 pasos, reglas de negocio | ✅ Completo |
| `IDENTITY.md` | Nombre, emoji, empresa, timezone | ✅ Completo |
| `USER.md` | Erwin Daza, preferencias, canales | ✅ Completo |
| `TOOLS.md` | Endpoints API, WhatsApp, email, Excel specs | ✅ Completo |
| `HEARTBEAT.md` | Chequeo API, sobrecargas, respuestas | ✅ Completo |
| `skills/ingesta-excel/` | Procesar Excel de repartidores | ✅ Completo |
| `skills/deteccion-sobrecarga/` | Detectar comunas con déficit | ✅ Completo |
| `skills/matching-deliveries/` | Motor de scoring y ranking | ✅ Completo |
| `skills/contacto-whatsapp/` | Envío y clasificación WhatsApp | ✅ Completo |
| `skills/gestion-asignaciones/` | Asignaciones, cancelaciones, no-show | ✅ Completo |
| `skills/reporte-operativo/` | Reportes automáticos y bajo demanda | ✅ Completo |

### Infraestructura

| Archivo | Descripción | Estado |
|---|---|---|
| `Dockerfile` | Python 3.12, FastAPI | ✅ Completo |
| `docker-compose.yml` | API + PostgreSQL + Dashboard | ✅ Completo |
| `.env.example` | Template de variables | ✅ Completo |
| `openclaw.json` | Config de referencia OpenClaw | ✅ Completo |
| `pyproject.toml` | Dependencias Python | ✅ Completo |

## Pendientes

### Próximos pasos inmediatos
- [ ] Recibir configuración SSH para conexión al VM (nueva rama)
- [ ] Desplegar backend FastAPI + PostgreSQL en el VM
- [ ] Copiar workspace de OpenClaw al VM (`~/.openclaw/workspace/`)
- [ ] Configurar variables de entorno en producción (.env)
- [ ] Probar integración OpenClaw ↔ Backend API

### Mejoras pendientes
- [ ] Alembic migrations para esquema de BD
- [ ] Tests unitarios y de integración
- [ ] CI/CD pipeline (GitHub Actions)
- [ ] Sample data (Excel de ejemplo para pruebas)
- [ ] Monitoreo y logging centralizado
- [ ] Rate limiting en la API
- [ ] Autenticación/API keys

### Extensiones por skill (ver `<!-- TODO -->` en cada SKILL.md)
- [ ] Predicción de sobrecarga con ML
- [ ] Google Maps API para distancias reales
- [ ] WhatsApp Flows para UX interactiva
- [ ] Tracking GPS de repartidores
- [ ] Dashboard en Google Data Studio
- [ ] Soporte multi-idioma

## Notas

- **OpenClaw NO se instala en este PC**. Ya está corriendo en el VM de GCP.
- Los archivos `openclaw_workspace/` son plantillas de desarrollo que se despliegan al VM.
- La conexión SSH al VM vendrá en otra rama del repositorio.
- Cada archivo de skill tiene secciones `## Extensiones Pendientes` con TODOs comentados para guiar al desarrollador.
