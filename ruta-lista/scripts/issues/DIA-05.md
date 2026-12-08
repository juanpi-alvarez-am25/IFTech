**Área:** Front -- **Responsable:** Fausto Kegel -- **Apoyo:** un ayudante de pantallas -- **Estimación:** 1 h 15 min (9:15 a 10:30) -- **Depende de:** DIA-02, PRE-10 -- **Etiquetas:** `dia-miercoles` `front` `l18` `nucleo-mvp`

COMO jefe de logística QUIERO ver todos los tramos de acceso coloreados y abrir el detalle de cada uno PARA decidir en segundos si un camión puede entrar.

**DESCRIPCIÓN**
Implementar en `dispositivo/app.py` la pantalla principal según el wireframe: mapa folium con `tiles=None` (H7) y los tramos coloreados con `estado_tramos()`, leyenda, selector "Soy:" (H6) y refresco automático. Al hacer click en un tramo se abre el panel con el estado, el motivo, los eventos vigentes (tipo, origen, fecha, antigüedad, link a la fuente y foto) y los antecedentes (H2). Mientras DIA-04 no esté mergeado, se usa un `estado_tramos` falso con datos fijos.

**CRITERIOS DE ACEPTACIÓN**
- El mapa muestra los 5 o 6 tramos con el color correcto según el motor de reglas.
- Al hacer click en un tramo se abre su panel. Cada evento muestra la fuente con link y la fecha, y cada dato muestra su antigüedad.
- La leyenda explica los 4 colores en una línea cada uno.
- Dos pestañas abiertas se actualizan solas (o con el botón "Actualizar").
- Anda sin internet.

**TAREAS TÉCNICAS**
- [ ] Hacer el layout: selector "Soy:", switch "Sin señal" (lo conecta DIA-08), mapa y panel lateral
- [ ] Dibujar los tramos de colores con `folium.GeoJson` y un `style_function`
- [ ] Capturar el click con `st_folium` y el id del tramo
- [ ] Armar el panel del tramo con los eventos, la fuente, la foto y los antecedentes
- [ ] Agregar la leyenda y la etiqueta de antigüedad
- [ ] Agregar el refresco automático
- [ ] Mergear antes de las 10:30
