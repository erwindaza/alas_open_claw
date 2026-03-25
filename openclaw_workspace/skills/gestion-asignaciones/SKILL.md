---
name: gestion_asignaciones
description: Gestiona la asignación formal de repartidores a comunas sobrecargadas después del contacto exitoso.
user-invocable: true
---

# Gestión de Asignaciones

Administra las asignaciones formales de repartidores third-party a comunas sobrecargadas una vez que aceptan la oferta.

## Flujo de asignación

1. Repartidor **acepta** vía WhatsApp
2. Crear asignación en `POST /api/v1/operations/assign`
3. Enviar **confirmación** por WhatsApp
4. Actualizar **demanda** de la comuna (restar capacidad asignada)
5. Registrar en **dashboard**

## Crear asignación

```json
POST /api/v1/operations/assign
{
  "delivery_id": 123,
  "comuna": "Maipu",
  "fecha": "2026-03-25",
  "turno": "AM",
  "paquetes_asignados": 45
}
```

## Estados de asignación

| Estado | Descripción |
|---|---|
| `pendiente` | Asignación creada, esperando inicio de turno |
| `en_curso` | Repartidor en turno activo |
| `completada` | Turno finalizado exitosamente |
| `cancelada` | Cancelada antes del turno |
| `no_show` | Repartidor no se presentó |

## Reglas de negocio

- ✅ Un repartidor solo puede tener **una asignación activa** por fecha/turno
- ✅ Verificar que la comuna aún necesita cobertura antes de asignar
- ✅ Actualizar el backlog de la comuna al asignar
- ⚠️ Si el repartidor cancela, volver a ejecutar matching para esa comuna
- ❌ No asignar si la necesidad ya fue cubierta por otros repartidores

## Cancelación

Si un repartidor cancela:
1. Cambiar estado a `cancelada`
2. Restaurar la necesidad en la comuna
3. Re-ejecutar matching para buscar reemplazo
4. Si es dentro de 2h del turno → marcar alerta crítica
5. Notificar a ddaza@alasxpress.com si es crítico

## No-show

Si un repartidor no se presenta:
1. Cambiar estado a `no_show`
2. Registrar en historial del delivery (afecta score futuro)
3. Reducir fidelización_score del repartidor
4. Buscar reemplazo inmediato
5. Notificar al coordinador

## Tracking durante turno

Verificar periódicamente:
- ¿El repartidor se presentó?
- ¿Está avanzando con las entregas?
- ¿Hay problemas reportados?

## Formato de reporte

```
📋 ASIGNACIONES — {fecha}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total asignadas: {n}
✅ Completadas: {c}
🔄 En curso: {e}
⏳ Pendientes: {p}
❌ Canceladas: {x}
🚫 No-show: {ns}

Comunas cubiertas: {comunas}
Paquetes asignados: {total_paq}
```

---

## Extensiones Pendientes

<!-- TODO: Agregar aquí nuevas funcionalidades para esta skill -->
<!-- Ejemplos de extensiones posibles:
- Tracking GPS en tiempo real del repartidor
- Cálculo de pago/compensación por asignación
- Evaluación post-turno automática
- Reasignación inteligente si hay cancelación
- Integración con sistema de despacho principal
-->
