# 📦 Agente Logístico — Alas Xpress

Sistema de despacho logístico inteligente que utiliza un agente AI (OpenClaw) para detectar comunas sobrecargadas, encontrar repartidores third-party disponibles, contactarlos por WhatsApp y gestionar asignaciones.

> **Nota:** OpenClaw corre en una VM de GCP. Este repositorio es el **código fuente de desarrollo**. Los archivos en `openclaw_workspace/` son plantillas que se despliegan al VM vía SSH.

## Arquitectura

```
┌─────────────────────────────────────────────────────┐
│                   GCP VM (producción)               │
│  ┌──────────┐  ┌───────────┐  ┌──────────────────┐ │
│  │ OpenClaw │─▶│ FastAPI   │─▶│ PostgreSQL       │ │
│  │ (agente) │  │ Backend   │  │ agente_logistico │ │
│  └────┬─────┘  └───────────┘  └──────────────────┘ │
│       │                                             │
│       ├── WhatsApp Business API                     │
│       ├── Email (ddaza@alasxpress.com)              │
│       └── Streamlit Dashboard (:8501)               │
└─────────────────────────────────────────────────────┘
        ▲
        │ SSH
        │
┌───────┴─────────────────────────────────────────────┐
│              Este repo (desarrollo local)           │
│  openclaw_workspace/  ← plantillas del agente       │
│  app/                 ← backend FastAPI             │
│  dashboard/           ← Streamlit                   │
│  openclaw.json        ← config de referencia        │
└─────────────────────────────────────────────────────┘
```

## Estructura del Proyecto

```
alas_open_claw/
├── app/                          # Backend FastAPI
│   ├── config.py                 # Settings con pydantic-settings
│   ├── database.py               # SQLAlchemy + PostgreSQL
│   ├── models.py                 # 10 tablas, enums, relaciones
│   ├── schemas.py                # Pydantic v2 schemas
│   ├── main.py                   # App FastAPI con lifespan
│   ├── routers/                  # Endpoints API
│   │   ├── deliveries.py
│   │   ├── demand.py
│   │   ├── operations.py
│   │   └── dashboard_router.py
│   └── services/                 # Lógica de negocio
│       ├── ingesta.py            # Procesamiento Excel/CSV
│       ├── demanda.py            # Detección de sobrecarga
│       ├── matching.py           # Motor de scoring
│       ├── contacto.py           # WhatsApp + clasificación
│       └── dashboard.py          # Métricas operativas
├── dashboard/
│   └── app.py                    # Streamlit dashboard
├── openclaw_workspace/           # ⚠️ PLANTILLAS para el VM
│   ├── SOUL.md                   # Personalidad del agente
│   ├── AGENTS.md                 # Instrucciones operativas
│   ├── IDENTITY.md               # Identidad (LogiClaw)
│   ├── USER.md                   # Perfil del coordinador
│   ├── TOOLS.md                  # Referencia de herramientas
│   ├── HEARTBEAT.md              # Chequeos periódicos
│   └── skills/                   # Habilidades del agente
│       ├── ingesta-excel/
│       ├── deteccion-sobrecarga/
│       ├── matching-deliveries/
│       ├── contacto-whatsapp/
│       ├── gestion-asignaciones/
│       └── reporte-operativo/
├── openclaw.json                 # Config de referencia
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── pyproject.toml
└── PROJECT_STATUS.md             # Estado actual del proyecto
```

## Flujo de Trabajo

### Desarrollo (este PC)
1. Editar código en `app/`, `dashboard/`, `openclaw_workspace/`
2. Commit y push a GitHub
3. Conectar al VM por SSH (rama con config SSH próximamente)

### Despliegue (VM GCP vía SSH)
```bash
# Conectar al VM
ssh usuario@IP_DEL_VM

# Clonar o pull del repo
cd ~/alas_open_claw && git pull

# Desplegar workspace de OpenClaw
cp -r openclaw_workspace/* ~/.openclaw/workspace/
cp openclaw.json ~/.openclaw/openclaw.json

# Levantar backend
docker compose up -d
```

## Cómo Agregar Skills

Crear directorio en `openclaw_workspace/skills/nombre-skill/` con un `SKILL.md`:

```markdown
---
name: nombre_skill
description: Qué hace esta skill
user-invocable: true
---

# Nombre de la Skill

Instrucciones para el agente...
```

Cada skill tiene una sección `## Extensiones Pendientes` con TODOs para guiar al desarrollador.

## API Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/v1/deliveries/upload` | Cargar Excel de deliveries |
| GET | `/api/v1/deliveries/` | Listar deliveries |
| POST | `/api/v1/demand/load` | Cargar demanda por comuna |
| GET | `/api/v1/demand/overloaded` | Comunas sobrecargadas |
| POST | `/api/v1/matching/run` | Ejecutar matching |
| POST | `/api/v1/contact/send` | Enviar mensaje WhatsApp |
| POST | `/api/v1/contact/webhook` | Webhook respuestas WhatsApp |
| POST | `/api/v1/operations/assign` | Asignar repartidor |
| GET | `/api/v1/dashboard/summary` | Resumen operativo |
| GET | `/api/v1/dashboard/performance` | Métricas de performance |

## Score de Matching

| Factor | Puntos |
|--------|--------|
| Misma comuna | 40 |
| Comuna vecina | 20 |
| Disponible hoy | 30 |
| Capacidad ≥ 30 | 25 |
| Fidelización ≥ 0.7 | 20 |
| Tasa aceptación ≥ 0.7 | 15 |
| Participación reciente | 10 |

## Licencia

Privado — Alas Xpress © 2025
