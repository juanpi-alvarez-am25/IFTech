**Área:** Front -- **Responsable:** Fausto Kegel -- **Apoyo:** Juan Alvarez (revisión desde el lado del pitch) -- **Estimación:** 3 h -- **Fecha límite:** martes 8, 18:00 -- **Depende de:** PRE-04, PRE-05 -- **Etiquetas:** `prep` `front` `requiere-ok-codigo-previo`

COMO equipo QUIERO saber exactamente qué va en cada pantalla y confirmar que las partes técnicas riesgosas funcionan PARA que el miércoles el front se arme rápido y sin sorpresas.

**DESCRIPCIÓN**
Dibujar (en papel, Excalidraw o Figma) las 5 pantallas: **Mapa con panel del tramo**, **Reportar**, **Recomendación de ruta**, **Unidades a revisar** y **Ficha de unidad**, más la página de servidor **Validar eventos**. Hacer una prueba técnica descartable que confirme los 3 riesgos técnicos: (1) hacer click en una línea de folium devuelve el id del tramo a Streamlit, (2) dos pestañas ven el mismo estado vía SQLite con refresco automático (H6), y (3) `tiles=None` se ve bien (H7).

**CRITERIOS DE ACEPTACIÓN**
- Hay wireframes de las 6 pantallas en `docs/wireframes/` (con fotos o exportaciones).
- Cada pantalla indica qué dato muestra y de qué entidad del contrato sale.
- La prueba técnica confirma los 3 riesgos y se anota en `docs/decisiones-tecnicas.md`: qué funcionó, qué no y qué componente o versión usar.
- Si la organización no permite código previo, la prueba técnica **no se sube al repo** y solo queda el aprendizaje.

**TAREAS TÉCNICAS**
- [ ] Hacer el wireframe del mapa: tramos de colores, leyenda, etiqueta "dato de hace X h", switch "Sin señal" y selector "Soy:"
- [ ] Hacer el wireframe del panel del tramo: estado, eventos vigentes con fuente y fecha, antecedentes y foto
- [ ] Hacer el wireframe del formulario de reporte y del campo de texto libre de IA-3
- [ ] Hacer el wireframe de la recomendación de ruta: dos rutas, minutos y motivo
- [ ] Hacer los wireframes de L05: la lista ordenada con motivo y la ficha con la línea de tiempo de los 3 orígenes
- [ ] Hacer el wireframe de Validar eventos: texto original, extracción y botones Aprobar, Corregir y Descartar
- [ ] Prueba técnica: `streamlit-folium` con `last_object_clicked` sobre GeoJSON
- [ ] Prueba técnica: 2 pestañas, escritura en SQLite y `streamlit-autorefresh`
- [ ] Anotar las versiones que funcionaron para PRE-11
