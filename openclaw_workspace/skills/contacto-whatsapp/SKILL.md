---
name: contacto_whatsapp
description: Gestiona el contacto con repartidores third-party vía WhatsApp, envía ofertas, procesa respuestas y clasifica intenciones.
user-invocable: true
---

# Contacto WhatsApp con Deliveries

Maneja todo el flujo de contacto con repartidores third-party a través de WhatsApp.

## Flujo de contacto

1. **Seleccionar candidatos** del matching ya ejecutado
2. **Enviar mensaje WhatsApp** con oferta de turno
3. **Esperar respuesta** (ventana de espera configurable)
4. **Clasificar respuesta** (acepta / rechaza / condicional / sin_respuesta)
5. **Procesar** según clasificación

## Envío de mensajes

Usa `POST /api/v1/contact/send` con payload:
```json
{
  "delivery_id": 123,
  "canal": "whatsapp",
  "comuna": "Maipu",
  "paquetes": 45,
  "turno": "AM"
}
```

## Plantillas de mensaje

### Oferta de turno
```
Hola {nombre}, te contacto de Alas Xpress 📦
Tenemos disponibilidad para turno {turno} en {comuna}.
Carga estimada: {paquetes} paquetes.

¿Te interesa tomar este turno?
Responde:
✅ SÍ — para confirmar
❌ NO — para rechazar
🔄 INFO — si necesitas más detalles
```

### Confirmación de asignación
```
✅ ¡Confirmado! Quedas asignado para:
📍 {comuna} — Turno {turno}
📦 {paquetes} paquetes aprox.
📅 {fecha}
🕐 Hora presentación: {hora}

¿Dudas? Escribe AYUDA
```

## Clasificación de respuestas

Usa `POST /api/v1/contact/webhook` para procesar mensajes entrantes.

Patrones de clasificación:
- **ACEPTA**: sí, dale, confirmo, acepto, ok, va, bueno, perfecto, listo
- **RECHAZA**: no, no puedo, paso, rechazo, imposible, negativo
- **CONDICIONAL**: depende, tal vez, quizás, a qué hora, cuánto pagan, más info
- **SIN_RESPUESTA**: sin respuesta después de ventana de espera

## Reglas de contacto

- ⏰ **Horario de contacto**: 7:00 a 21:00 CLT
- 🔄 **Anti-recontacto**: No recontactar dentro de la misma ventana operativa
- ❌ **Rechazo reciente**: Si rechazó, esperar mínimo 8 horas antes de recontactar
- 📊 **Máximo intentos**: 3 intentos por repartidor por solicitud
- ⚡ **Prioridad**: Contactar primero a los de mayor score

## Manejo de respuestas condicionales

Si la respuesta es condicional:
1. Responder con información adicional solicitada
2. Dar un plazo de 30 minutos para respuesta definitiva
3. Si no responde, clasificar como sin_respuesta y pasar al siguiente candidato

## Escalamiento

Si ningún candidato acepta en 2 horas:
1. Notificar a ddaza@alasxpress.com por email
2. Expandir búsqueda a más comunas vecinas
3. Reportar situación crítica en dashboard

## Formato de reporte de contacto

```
📱 CONTACTO — {comuna} ({fecha})
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contactados: {n}
✅ Aceptaron: {a}
❌ Rechazaron: {r}
🔄 Condicionales: {c}
⏳ Sin respuesta: {s}
Falta cubrir: {pendiente} paquetes
```

---

## Extensiones Pendientes

<!-- TODO: Agregar aquí nuevas funcionalidades para esta skill -->
<!-- Ejemplos de extensiones posibles:
- Templates de mensaje personalizados por comuna
- Mensaje de seguimiento automático post-turno
- Encuesta de satisfacción al repartidor
- Soporte multi-idioma (español/haitiano)
- Integración con WhatsApp Flows para UX interactiva
-->
