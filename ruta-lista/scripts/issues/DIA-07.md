**Área:** Backend / Lógica -- **Responsable:** Kevin Ouviña -- **Apoyo:** Fausto Kegel (pantalla) -- **Estimación:** 1 h (11:00 a 12:00) -- **Depende de:** corte de las 11:00 aprobado, DIA-04, PRE-05 -- **Etiquetas:** `dia-miercoles` `l18` `extra-condicionado`

COMO jefe de logística QUIERO que la app me diga por cuál ruta mandar el camión y cuánto tiempo extra cuesta PARA decidir entre desviar, esperar o salir.

**DESCRIPCIÓN**
Implementar `nucleo/rutas.py` según H1 y H8: para un destino, calcular el tiempo penalizado de cada ruta y recomendar la mejor. Una pantalla chica muestra las 2 rutas, sus minutos, el motivo y el aviso cuando la alternativa supera el tiempo extra aceptable. **Solo se empieza si L18 está completo a las 11:00.**

**CRITERIOS DE ACEPTACIÓN**
- `recomendar(destino, ahora) -> {recomendada, rutas: [{id, tiempo_total, bloqueada, motivos}], extra_vs_base, supera_aceptable}` funciona.
- Si se reporta y confirma un corte en el tramo exclusivo de la ruta principal, **la recomendación cambia a la alternativa** en la pantalla (es el momento fuerte de la demo).
- Si las dos rutas están bloqueadas o la alternativa supera el tiempo extra aceptable, aparece "Esperar o consultar".
- Hay tests para estos 3 casos.

**TAREAS TÉCNICAS**
- [ ] Escribir `rutas.py` con la penalización por color y tipo
- [ ] Escribir los tests de los 3 casos
- [ ] Hacer la pantalla o sección "Ruta recomendada" con el selector de destino
- [ ] Integrar con el refresco automático, para que cambie sola al confirmar el corte
- [ ] Agregar el campo editable de tiempo extra aceptable
