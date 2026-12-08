**Área:** Backend / Lógica -- **Responsable:** Kevin Ouviña -- **Apoyo:** Pablo Ruiz Diaz (revisión) -- **Estimación:** 3 h -- **Fecha límite:** martes 8, 18:00 -- **Depende de:** PRE-04 -- **Etiquetas:** `prep` `l18` `nucleo-mvp`

COMO equipo QUIERO las reglas de color, confirmación, cierre, vencimiento y recomendación de ruta escritas como tablas y casos de prueba PARA programarlas (o generarlas con IA) en una hora el miércoles sin discutirlas.

**DESCRIPCIÓN**
Convertir H2, H3, H4, H5, H8, H9 y H1 en una especificación sin ambigüedades. Cada regla lleva casos "dado / cuando / entonces". Estos casos se convierten en tests de pytest el miércoles (o antes, si se permite código previo). Incluye el reloj de demo (H18).

**CRITERIOS DE ACEPTACIÓN**
- `docs/reglas-l18.md` tiene la tabla de color con su orden de prioridad, la regla de coincidencia, la regla de cierre, las vigencias por tipo y la fórmula de penalización de la ruta.
- Hay al menos **15 casos de prueba**, que incluyen: reporte único, que da amarillo; dos choferes distintos, que da rojo; el mismo chofer dos veces, que sigue en amarillo; reporte vencido, que deja de contar; "sin novedad", que da verde; dato de más de 12 h, que da gris; rojo con dato viejo, que muestra rojo con antigüedad; 2 "liberado", que cierra; corte en el tramo exclusivo, que cambia la ruta recomendada; alternativa que supera el tiempo aceptable, que da "esperar o consultar".
- Todos los valores numéricos salen de `config.py` y no están escritos en las reglas.

**TAREAS TÉCNICAS**
- [ ] Escribir la tabla de estados del evento (pendiente, confirmado, posiblemente liberado, cerrado, vencido) y sus transiciones
- [ ] Escribir la función conceptual `color_tramo(tramo, eventos, verificaciones, ahora)` y su orden de prioridad
- [ ] Escribir la regla de coincidencia (tramo, tipo, vigencia, chofer distinto, km ±2)
- [ ] Escribir la fórmula de la ruta: `tiempo_base + Σ penalizaciones`, donde un bloqueo vale infinito
- [ ] Escribir los 15 o más casos "dado / cuando / entonces"
- [ ] Definir `config.py` con todos los umbrales
- [ ] (Si se permite código previo) pasar los casos a `tests/test_reglas_l18.py`
- [ ] Revisión de Pablo
