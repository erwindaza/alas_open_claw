---
name: reporte_operativo
description: Genera reportes operativos periódicos y bajo demanda sobre el estado logístico, comunas, asignaciones y performance de deliveries.
user-invocable: true
---

# Reporte Operativo

Genera reportes de estado logístico para el coordinador.

## Tipos de reporte

### 1. Reporte de Estado (bajo demanda)
Usa `GET /api/v1/dashboard/summary` para obtener datos actuales.

```
📊 ESTADO OPERATIVO — {fecha} {hora}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔴 Comunas Sobrecargadas: {n}
{lista de comunas con exceso y prioridad}

📦 Deliveries Activos: {total}
  - Propios: {propios}
  - Third-party: {tp}
  - Disponibles hoy: {disp}

📱 Contactos del día:
  - Enviados: {env}
  - Aceptaron: {ace}
  - Rechazaron: {rec}
  - Pendientes: {pen}

📋 Asignaciones del día:
  - Activas: {act}
  - Completadas: {comp}
  - Canceladas: {canc}

⚠️ Alertas: {alertas}
```

### 2. Reporte Matutino (automático 7:00 CLT)
Resumen de la jornada que inicia:
- Comunas con riesgo de sobrecarga
- Deliveries disponibles vs necesidad
- Asignaciones pendientes de confirmación
- Acciones recomendadas

### 3. Reporte Vespertino (automático 18:00 CLT)
Resumen de cierre:
- Resultado de asignaciones del día
- Comunas que quedaron sin cubrir
- Performance de deliveries asignados
- Métricas vs día anterior

### 4. Reporte de Performance (semanal)
Usa `GET /api/v1/dashboard/performance` para métricas detalladas.

```
📈 PERFORMANCE SEMANAL — Semana {n}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Tasa de aceptación global: {ta}%
Tiempo promedio de respuesta: {tr} min
No-shows: {ns}
Comunas más problemáticas: {top3}

Top Deliveries:
#1 {nombre} — Score: {s} | Aceptación: {a}%
#2 {nombre} — Score: {s} | Aceptación: {a}%
#3 {nombre} — Score: {s} | Aceptación: {a}%

Deliveries con bajo rendimiento:
{lista con recomendaciones}
```

## Canales de reporte

- **WhatsApp**: Reportes resumidos y alertas críticas al coordinador
- **Email**: Reportes completos con tablas detalladas a ddaza@alasxpress.com
- **Dashboard**: Visualización en tiempo real en Streamlit

## Alertas automáticas

Enviar alerta inmediata cuando:
- 🔴 Comuna con >50 paquetes de exceso sin candidatos
- 🔴 Todos los candidatos de una comuna rechazaron
- 🟡 No-show detectado en turno activo
- 🟡 Cancelación dentro de 2h del turno
- 🟡 Tasa de respuesta del día <30%

## Formato de alerta

```
⚠️ ALERTA {nivel} — {timestamp}
{descripción del problema}
Impacto: {impacto}
Acción requerida: {acción}
```

---

## Extensiones Pendientes

<!-- TODO: Agregar aquí nuevas funcionalidades para esta skill -->
<!-- Ejemplos de extensiones posibles:
- Reporte comparativo semana vs semana
- Exportación a PDF/Excel automática
- Dashboard en Google Data Studio
- KPIs configurables por el usuario
- Reporte de costos por comuna/repartidor
-->
