---
name: deteccion_sobrecarga
description: Detecta comunas con sobrecarga operativa y genera alertas cuando la demanda supera la capacidad oficial.
user-invocable: true
---

# Detección de Sobrecarga por Comuna

Detecta automáticamente cuando una comuna tiene más paquetes de los que puede manejar el delivery oficial.

## Fórmula

```
necesidad_apoyo = volumen_paquetes - capacidad_delivery_oficial + backlog
```

Si `necesidad_apoyo > 0`, la comuna está sobrecargada.

## Cómo usar

1. Consulta el endpoint `GET /api/v1/demand/overload/communes?fecha={fecha}` para obtener las comunas sobrecargadas.
2. Si el usuario pide cargar demanda, usa `POST /api/v1/demand/load` con formato JSON o `POST /api/v1/demand/load-excel` con archivo.
3. Puedes activar la creación automática de solicitudes de apoyo con `auto_create_requests=true`.

## Datos de demanda esperados

- `fecha` — Fecha de la operación
- `comuna` — Nombre de la comuna
- `volumen_paquetes` — Cantidad total de paquetes a entregar
- `capacidad_delivery_oficial` — Cuántos paquetes puede cubrir el equipo oficial
- `backlog` — Paquetes pendientes de días anteriores (opcional)
- `prioridad_operativa` — baja/media/alta/critica (opcional)

## Priorización

Las comunas se procesan en este orden:
1. **Crítica** — Requiere acción inmediata
2. **Alta** — Requiere atención prioritaria
3. **Media** — Atención normal
4. **Baja** — Puede esperar

## Regla de contacto inmediato

Si `necesidad_apoyo > 50` paquetes, activar proceso de contacto inmediatamente sin esperar confirmación del operador.

## Formato de alerta

```
🔴 ALERTA SOBRECARGA — {comuna}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📦 Volumen: {volumen} paquetes
🏢 Capacidad oficial: {capacidad}
⚠️ Déficit: {necesidad} paquetes
📊 Backlog: {backlog}
🎯 Prioridad: {prioridad}
👥 Repartidores necesarios: {ceil(necesidad/30)}
```

---

## Extensiones Pendientes

<!-- TODO: Agregar aquí nuevas funcionalidades para esta skill -->
<!-- Ejemplos de extensiones posibles:
- Predicción de sobrecarga con datos históricos (ML)
- Integración con clima para ajustar capacidad
- Alertas por Slack/Telegram además de WhatsApp
- Heatmap visual de comunas
- Umbrales dinámicos por comuna basados en historial
-->
