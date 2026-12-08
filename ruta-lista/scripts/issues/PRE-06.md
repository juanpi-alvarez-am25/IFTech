**Área:** Datos -- **Responsable:** Julieta Fernandez -- **Apoyo:** Juan Alvarez -- **Estimación:** 3 h -- **Fecha límite:** martes 8, 14:00 (Bryan las necesita para probar los prompts) -- **Depende de:** PRE-05 (para asignar tramos) -- **Etiquetas:** `prep` `datos` `ia` `l18`

COMO equipo QUIERO entre 15 y 20 noticias reales y verificadas sobre el estado de las rutas de la zona PARA que el mapa muestre antecedentes con fuente y la IA tenga material real para extraer.

**DESCRIPCIÓN**
Buscar notas de Diario Río Negro, LM Neuquén, comunicados de Vialidad Provincial o Nacional y otros medios locales sobre cortes, protestas, baches, viento, nieve y obras en las rutas de acceso a Vaca Muerta. NotebookLM o un buscador sirven para **encontrar** las notas, pero cada una se abre y se verifica a mano. Se guarda el **texto completo** de cada nota para que la IA trabaje sin internet el miércoles.

**CRITERIOS DE ACEPTACIÓN**
- `datos/noticias.csv` tiene de 15 a 20 filas con: `id`, `medio`, `url`, `fecha_publicacion`, `titulo`, `texto` (completo), `tramo_sugerido` y `verificada_por`.
- Todos los links abren y la fecha coincide con la del medio.
- Hay al menos 5 noticias de tipo estructural (estado del camino) y 5 de tipo coyuntural (corte, protesta o clima), según H2.
- Hay 10 noticias etiquetadas a mano (tramo, tipo, fecha del evento) en `datos/referencia/noticias_gold.csv`, para medir la IA en PRE-07.

**TAREAS TÉCNICAS**
- [ ] Buscar notas con palabras clave: "corte ruta 7 Añelo", "Vialidad Neuquén ruta 7", "piquete Vaca Muerta", "viento ruta 22 Neuquén", y otras parecidas
- [ ] Verificar cada link, fecha y lugar
- [ ] Copiar el texto completo a la planilla (no solo el link)
- [ ] Clasificar la clase: estructural o coyuntural
- [ ] Asignar el tramo sugerido usando PRE-05
- [ ] Etiquetar a mano 10 noticias para el set de referencia
- [ ] Pasarle el CSV a Bryan antes del martes 14:00
