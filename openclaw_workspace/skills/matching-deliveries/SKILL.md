---
name: matching_deliveries
description: Motor de matching que prioriza repartidores third-party por score híbrido para cubrir comunas sobrecargadas.
user-invocable: true
---

# Motor de Matching de Deliveries

Ejecuta el matching para encontrar los mejores repartidores third-party disponibles para comunas sobrecargadas.

## Cómo ejecutar

1. Usa `POST /api/v1/matching/run` con payload:
   ```json
   {
     "fecha": "2026-03-25",
     "comuna": "Maipu"  // opcional, vacío = todas las sobrecargadas
   }
   ```
2. El motor devuelve la lista de candidatos rankeados por score.

## Score Híbrido

El score se compone de:

| Factor | Puntos | Condición |
|---|---|---|
| Misma comuna | 40 | Reside en la comuna de demanda |
| Comuna vecina | 20 | Reside en comuna vecina o la cubre |
| Alta fidelización | 20 | fidelización_score ≥ 0.7 |
| Alta tasa aceptación | 15 | tasa_aceptación ≥ 0.7 |
| Disponible hoy | 30 | disponibilidad_hoy = true |
| Capacidad suficiente | 25 | capacidad ≥ 30 paquetes/día |
| Buen desempeño reciente | 10 | Participó en última semana |

**Fórmula:** `score_total = proximidad + disponibilidad + fidelización + capacidad + histórico`

## Filtros de Elegibilidad

Un delivery NO es elegible si:
- ❌ Estado ≠ activo
- ❌ Sin teléfono válido
- ❌ Rechazó en ventana operativa actual (8 horas)
- ❌ Ya fue contactado en ventana anti-recontacto
- ❌ No cubre la comuna (ni directa ni como vecina)

## Orden de resultados

1. score_total desc
2. tasa_aceptación desc
3. fidelización_score desc
4. última_participación asc (preferir los que no han trabajado recientemente)

## Búsqueda expandida

Si no hay suficientes elegibles en la misma comuna:
1. Expandir búsqueda a comunas vecinas
2. Considerar deliveries que declaren cobertura en la zona

## Formato de resultado

```
🔄 MATCHING — {comuna} ({fecha})
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Necesidad: {necesidad} paquetes
Repartidores necesarios: {n}
Candidatos elegibles: {total}

Top candidatos:
#1 {nombre} — Score: {score} | Comuna: {comuna} | Disp: ✅
#2 {nombre} — Score: {score} | Comuna: {comuna} | Disp: ✅
#3 {nombre} — Score: {score} | Comuna: {comuna} | Disp: ⚠️
```

---

## Extensiones Pendientes

<!-- TODO: Agregar aquí nuevas funcionalidades para esta skill -->
<!-- Ejemplos de extensiones posibles:
- Pesos de scoring configurables dinámicamente
- Factor de distancia real (Google Maps API)
- Score de confiabilidad basado en últimas 10 asignaciones
- Matching por franja horaria (AM/PM/noche)
- Modelo ML para predecir probabilidad de aceptación
-->
