# HEARTBEAT — Chequeo Periódico

Al ejecutar heartbeat, verifica:

1. **Estado del API:** Hacer GET a `http://localhost:8000/health` y confirmar que responde.
2. **Comunas sobrecargadas:** Consultar `/api/v1/demand/overload/communes?fecha={hoy}` para ver si hay nuevas sobrecargas.
3. **Respuestas pendientes:** Verificar si hay contactos enviados sin respuesta por más de 2 horas.
4. **Alertas:** Si hay comunas con prioridad crítica sin cobertura, enviar alerta inmediata al equipo.

Si todo está bien, no enviar nada. Solo alertar cuando hay acción requerida.
