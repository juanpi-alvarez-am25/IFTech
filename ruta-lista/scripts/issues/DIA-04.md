**Área:** Backend / Lógica -- **Responsable:** Kevin Ouviña -- **Apoyo:** un ayudante (tests) -- **Estimación:** 1 h 45 min (9:15 a 11:00) -- **Depende de:** DIA-02, PRE-08 -- **Etiquetas:** `dia-miercoles` `l18` `nucleo-mvp`

COMO chofer QUIERO que el color de cada tramo refleje reglas claras y verificables PARA confiar en el mapa antes de entrar.

**DESCRIPCIÓN**
Implementar `nucleo/reglas_l18.py` a partir de `docs/reglas-l18.md`. Es lógica pura, sin pantalla: recibe tramos, eventos, verificaciones y `ahora`, y devuelve el color, el motivo y la antigüedad por tramo. Los casos de PRE-08 se convierten en tests de pytest (se pueden generar con IA y revisar a mano).

**CRITERIOS DE ACEPTACIÓN**
- `estado_tramos(ahora) -> [{tramo_id, color, motivo, eventos_vigentes, ultima_verificacion, antiguedad_h}]` funciona.
- `aplicar_reporte(reporte)` resuelve la coincidencia (H4), las confirmaciones con choferes distintos, la liberación y el cierre (H5).
- La vigencia por tipo y la clase estructural o coyuntural (H2, H8) se respetan.
- La prioridad de colores (H9) se respeta.
- Los 15 o más tests de PRE-08 pasan (`pytest tests/test_reglas_l18.py`).
- Todos los números salen de `config.py`.

**TAREAS TÉCNICAS**
- [ ] Escribir `config.py` con los valores de H8
- [ ] Escribir `aplicar_reporte` con la regla de coincidencia
- [ ] Escribir las transiciones de estado del evento
- [ ] Escribir `color_tramo` con su prioridad
- [ ] Escribir el cálculo de antigüedad usando `reloj.ahora()`
- [ ] Pasar los casos de PRE-08 a tests y hacerlos pasar
- [ ] Mergear antes de las 11:00
