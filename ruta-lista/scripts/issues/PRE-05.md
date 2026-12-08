**Área:** Datos -- **Responsable:** Julieta Fernandez -- **Apoyo:** Kevin Ouviña (tiempos de ruta) -- **Estimación:** 3 h -- **Fecha límite:** martes 8, 18:00 -- **Depende de:** PRE-04 (borrador) -- **Etiquetas:** `prep` `datos` `l18`

COMO jefe de logística QUIERO ver en el mapa los tramos de acceso reales a las locaciones de la demo PARA reconocer la zona y creer en lo que muestra la app.

**DESCRIPCIÓN**
Armar entre 5 y 6 tramos y 2 destinos con 2 rutas cada uno. Por ejemplo: Locación A (zona Añelo), con una ruta principal por la RP7 y el acceso de ripio, y una ruta alternativa. **Verificar sobre OpenStreetMap** los nombres de ruta y los km antes de usarlos. Dibujar las líneas a mano en [geojson.io](https://geojson.io) usando OSM como referencia visual. Son pocas líneas dibujadas a mano, lo cual respeta la política de uso de OSM. Incluir la atribución "© OpenStreetMap contributors" en el README.

**CRITERIOS DE ACEPTACIÓN**
- `datos/tramos.geojson` tiene de 5 a 6 LineString con las propiedades `id`, `nombre`, `ruta`, `km_inicio`, `km_fin` y `superficie`, según el contrato.
- `datos/rutas.json` tiene 2 destinos × 2 rutas, con la lista de tramos y el `tiempo_base_min` estimado (supuesto declarado).
- Al menos un tramo es compartido entre las dos rutas de un destino, para que un corte en el tramo exclusivo cambie la recomendación.
- Abre bien en geojson.io y en un mapa de folium de prueba.

**TAREAS TÉCNICAS**
- [ ] Elegir 2 destinos ficticios con ubicación verosímil cerca de Añelo
- [ ] Identificar en OSM las rutas reales de acceso (RP7 y otras candidatas) y anotar los km
- [ ] Dibujar los tramos en geojson.io y exportarlos
- [ ] Completar las propiedades de cada tramo
- [ ] Armar `rutas.json` con los tiempos base (por ejemplo, 50 km/h en asfalto y 30 km/h en ripio)
- [ ] Hacer una captura del mapa para los wireframes (PRE-10) y las slides
- [ ] Agregar la atribución de OSM y la aclaración "destinos ficticios"
