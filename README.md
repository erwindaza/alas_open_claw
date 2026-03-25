# 📦 Agente Logístico — Alas Xpress

Sistema de despacho logístico inteligente que utiliza un agente AI (OpenClaw) para detectar comunas sobrecargadas, encontrar repartidores third-party disponibles, contactarlos por WhatsApp y gestionar asignaciones.

## Arquitectura

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   OpenClaw   │────▶│  FastAPI API  │────▶│  PostgreSQL  │
│   (GCP VM)   │     │   Backend    │     │   Database   │
└──────┬───────┘     └──────────────┘     └──────────────┘
       │
       ├── WhatsApp Business API (contacto con deliveries)
       ├── Email (reportes a ddaza@alasxpress.com)
       └── Streamlit Dashboard (visualización)
```

## Componentes

### 1. Backend FastAPI (`app/`)
- **Ingesta**: Carga de deliveries desde Excel/CSV
- **Demanda**: Detección de comunas sobrecargadas
- **Matching**: Motor de scoring híbrido para priorizar repartidores
- **Contacto**: Envío de ofertas vía WhatsApp y clasificación de respuestas
- **Dashboard**: API de métricas operativas

### 2. OpenClaw Workspace (`openclaw_workspace/`)
Configuración del agente AI:
- `SOUL.md` — Personalidad y reglas del agente (LogiClaw)
- `AGENTS.md` — Flujo operativo de 8 pasos
- `IDENTITY.md` — Identidad del agente
- `USER.md` — Perfil del coordinador
- `TOOLS.md` — Referencia de herramientas/API
- `HEARTBEAT.md` — Chequeos periódicos
- `skills/` — Habilidades específicas del agente

### 3. Dashboard Streamlit (`dashboard/`)
Panel de control con vistas operativas, performance y gestión.

## Instalación

### Requisitos
- Python 3.12+
- PostgreSQL 16+
- Docker & Docker Compose (opcional)

### Con Docker (recomendado)

```bash
cp .env.example .env
# Editar .env con tus credenciales
docker compose up -d
```

- API: http://localhost:8000
- Dashboard: http://localhost:8501
- Docs API: http://localhost:8000/docs

### Sin Docker

```bash
# Crear entorno virtual
python -m venv .venv
source .venv/bin/activate

# Instalar dependencias
pip install -e .

# Configurar variables
cp .env.example .env

# Crear base de datos
createdb agente_logistico

# Ejecutar API
uvicorn app.main:app --reload

# Ejecutar dashboard (en otro terminal)
streamlit run dashboard/app.py
```

## Configuración OpenClaw

Copiar el workspace al directorio de OpenClaw en el GCP VM:

```bash
# En la VM de GCP
cp -r openclaw_workspace/ ~/.openclaw/workspace/
cp openclaw.json ~/.openclaw/openclaw.json
```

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
