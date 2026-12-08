**Área:** L05 -- **Responsable:** Santino Resch -- **Apoyo:** un ayudante (tests y pantalla del checklist) -- **Estimación:** 1 h (11:00 a 12:00) -- **Depende de:** DIA-09, PRE-09 -- **Etiquetas:** `dia-miercoles` `l05` `nucleo-mvp`

COMO jefe de logística QUIERO una lista de unidades ordenada por prioridad de revisión, con el motivo al lado, PARA decidir cuál sale, cuál va al taller y cuál se revisa en el próximo servicio.

**DESCRIPCIÓN**
Implementar `nucleo/reglas_l05.py` según H10 y H11, el formulario del checklist pre-viaje (sección 5.2 del proyecto) y la pantalla "Unidades a revisar".

**CRITERIOS DE ACEPTACIÓN**
- En el checklist, si falta el gato en U-07, aparece la alerta en el viaje y sube el puntaje de U-07.
- `puntaje(unidad, ahora) -> {total, banda, motivos: [str]}` funciona y coincide con los puntajes calculados a mano en PRE-09.
- La lista se ordena por puntaje y muestra la banda y el motivo. Por ejemplo: *"U-12 — Revisar antes del próximo viaje — Frenos: 3 registros en 6 meses (checklist, chofer y taller)"*.
- Un documento vencido muestra "No puede salir".
- Pasan los 10 tests de PRE-09.

**TAREAS TÉCNICAS**
- [ ] Escribir `reglas_l05.py` con los pesos en `config.py`
- [ ] Escribir los textos de motivo
- [ ] Hacer el formulario del checklist, que genera un registro de origen checklist
- [ ] Hacer la pantalla de lista ordenada con un link a la ficha (DIA-09)
- [ ] Pasar los casos de PRE-09 a tests
