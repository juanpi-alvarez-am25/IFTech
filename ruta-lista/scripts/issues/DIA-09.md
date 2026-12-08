**Área:** L05 / IA -- **Responsable:** Santino Resch -- **Apoyo:** Bryan Hernandez (IA-2, desde las 11:00), un ayudante de pantallas -- **Estimación:** 1 h 45 min (9:15 a 11:00) -- **Depende de:** DIA-02, PRE-07, PRE-09 -- **Etiquetas:** `dia-miercoles` `l05` `ia` `nucleo-mvp`

COMO jefe de mantenimiento QUIERO ver en una sola ficha todo lo que se registró de una unidad, sin importar de dónde vino, PARA detectar fallas repetidas que hoy están escondidas en el cuaderno del taller, en los checklists y en lo que dicen los choferes.

**DESCRIPCIÓN**
Importar las 3 fuentes dispersas (PRE-09). Cada registro sin componente pasa por **IA-2** (o por `fallback.py` si la IA no responde) y queda marcado con `componente_origen = ia` o `fallback`. La ficha muestra la línea de tiempo con el origen (checklist, chofer o taller), el componente, la fecha, el estado y una marca "clasificado por IA" **editable** por una persona. Para la demo: una vista **antes y después** (registros sueltos de un lado, ficha agrupada del otro).

**CRITERIOS DE ACEPTACIÓN**
- `python datos/importar_registros.py` clasifica todos los registros y los guarda.
- En U-12, los 3 registros de frenos de origen distinto quedan agrupados como **frenos**.
- La ficha muestra los datos de la unidad, la línea de tiempo y quién clasificó cada registro (IA, regla o persona).
- Una persona puede corregir el componente y la corrección se guarda como `manual`.
- Sin internet, la clasificación sale de la caché o del fallback.
- El acierto contra el set de referencia queda anotado en `docs/plan-ia.md`.

**TAREAS TÉCNICAS**
- [ ] Escribir el importador de las 3 fuentes al modelo `registro`
- [ ] Conectar IA-2 con `llm.completar_json` y el prompt `clasificador_v1`
- [ ] Escribir `fallback.py` con el diccionario de palabras clave
- [ ] Hacer la pantalla de la ficha con su línea de tiempo
- [ ] Hacer la vista antes y después para la demo
- [ ] Agregar la corrección manual del componente
- [ ] Medir el acierto y anotarlo
