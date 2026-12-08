**Área:** IA -- **Responsable:** Bryan Hernandez -- **Apoyo:** Julieta Fernandez (set de referencia), Santino Resch (registros) -- **Estimación:** 4 h -- **Fecha límite:** martes 8, 18:00 -- **Depende de:** PRE-02, PRE-04, PRE-06, PRE-09 -- **Etiquetas:** `prep` `ia` `nucleo-mvp`

COMO equipo QUIERO llegar al miércoles con los prompts probados y medidos PARA que la IA haga trabajo real desde las 9:15 y no perdamos la mañana ajustando prompts.

**DESCRIPCIÓN**
Diseñar y probar en el playground del proveedor (sin necesidad de código) los prompts de **IA-1 (extractor de noticias)** e **IA-2 (clasificador de registros)**, y en borrador IA-3 e IA-4. Elegir el proveedor según PRE-02, entre las opciones con plan gratuito y salida JSON. Medir el acierto contra el set de referencia. Guardar las salidas buenas: van a ser el **plan B en caché** (`ultimo.json` pre-generado).

**CRITERIOS DE ACEPTACIÓN**
- `servidor/prompts/` tiene `extractor_v1.md`, `clasificador_v1.md`, `reporte_v0.md` y `briefing_v0.md`, cada uno con: instrucción, esquema JSON de salida, 2 ejemplos (few-shot) y las reglas de las listas cerradas.
- El prompt del extractor exige `cita_textual` y prohíbe inventar URLs (la URL la pone el sistema).
- `docs/plan-ia.md` tiene una tabla de resultados: acierto en tramo y tipo de las 10 noticias, y acierto en componente de los 15 registros. Meta: 8 de 10 y 13 de 15.
- Proveedor y modelo elegidos, con el motivo y el límite del plan gratuito anotado.
- Cada integrante tiene la clave de la API en su `.env` local (nunca en el repo).
- Hay un `datos/cache_ia/` con las salidas aprobadas, que sirven de plan B.

**TAREAS TÉCNICAS**
- [ ] Crear una cuenta y una clave del proveedor elegido, y probar los límites gratuitos
- [ ] Escribir el prompt del extractor con su esquema: `[{tramo_id, km, tipo, clase, fecha_evento, cita_textual, confianza}]`
- [ ] Pasarle al prompt el catálogo de tramos (id, nombre, ruta, km) para que elija de esa lista
- [ ] Probarlo con las 10 noticias de referencia y anotar el acierto
- [ ] Iterar hasta la meta o documentar por qué no se llega
- [ ] Escribir el prompt del clasificador: `{componente, es_falla: bool, resumen}`
- [ ] Probarlo con los 15 registros de PRE-09
- [ ] Escribir el diccionario de palabras clave para `fallback.py` (plan B sin IA)
- [ ] Hacer un borrador de IA-3 (texto del chofer a formulario) e IA-4 (briefing citando ids)
- [ ] Documentar todo en `docs/plan-ia.md`
