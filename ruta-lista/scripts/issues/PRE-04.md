**Área:** Backend / Datos -- **Responsable:** Pablo Ruiz Diaz -- **Apoyo:** Kevin Ouviña, Santino Resch (revisión) -- **Estimación:** 3 h -- **Fecha límite:** martes 8, 14:00 (borrador el lunes a la noche) -- **Depende de:** — -- **Etiquetas:** `prep` `datos` `nucleo-mvp`

COMO equipo QUIERO un único contrato de datos acordado antes del miércoles PARA que 7 personas y los ayudantes trabajen en paralelo sin romper lo del otro.

**DESCRIPCIÓN**
Definir las entidades del documento del proyecto (tramo, ruta, evento, reporte, estado.json, unidad, registro, checklist) con las correcciones de la Parte 1. Hay que sumar: el campo `chofer_id` en el reporte (H4), el tipo `sin_novedad` y `liberado` (H3, H5), el campo `clase` del evento (`estructural` o `coyuntural`, H2), el campo `componente_origen` del registro (`manual`, `ia` o `fallback`, H12) y la entidad `ruta` (H1). Se escribe como documento (`docs/contrato-datos.md`) y, si el código previo está permitido, también como `nucleo/modelos.py` con Pydantic y `schema.sql`.

**CRITERIOS DE ACEPTACIÓN**
- `docs/contrato-datos.md` describe cada entidad con su campo, tipo, si es obligatorio y un ejemplo.
- Están las listas cerradas: `tipo_evento`, `estado_evento` (pendiente, confirmado, posiblemente_liberado, cerrado, vencido), `origen` (noticia, chofer), `componente` (8 valores), `origen_registro` (checklist, chofer, taller) y `estado_registro`.
- Hay un ejemplo JSON válido para cada entidad y un `estado.json` de ejemplo con `version` y `generado`.
- Kevin y Santino lo revisaron y aprobaron con comentarios en el PR.
- Queda marcado como **v1 congelada** después del ensayo del martes (PRE-14).

**TAREAS TÉCNICAS**
- [ ] Partir del modelo de datos de la sección 7 del documento del proyecto
- [ ] Agregar `chofer_id`, `clase`, `confirmaciones` (lista de chofer_id, no un número), `km` opcional, `cita_textual` y `revisado_por`
- [ ] Agregar la entidad `ruta`: `{id, destino, nombre, tramos: [ids], tiempo_base_min}`
- [ ] Agregar la entidad `checklist`: `{unidad, chofer_id, fecha, items: {rueda_auxilio: bool, ...}}`
- [ ] Definir el formato de ids (`tramo-xxx`, `ev-0001`, `U-12`, `r-0001`)
- [ ] Escribir `docs/contrato-datos.md` con ejemplos
- [ ] (Si se permite código previo) escribir `nucleo/modelos.py` con Pydantic y `schema.sql`
- [ ] Abrir el PR y pedir la revisión de Kevin y Santino
