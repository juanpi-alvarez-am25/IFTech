**Área:** Front / Backend -- **Responsable:** Fausto Kegel -- **Apoyo:** Kevin Ouviña (reglas), Bryan Hernandez (IA-3 si da el tiempo) -- **Estimación:** 1 h (10:30 a 11:30) -- **Depende de:** DIA-04, DIA-05 -- **Etiquetas:** `dia-miercoles` `front` `l18` `nucleo-mvp`

COMO chofer QUIERO reportar lo que veo en la ruta en menos de 15 segundos PARA avisarle al resto y que el mapa se actualice.

**DESCRIPCIÓN**
Implementar el formulario único del documento del proyecto (sección 4.2) con los tipos nuevos (`sin_novedad` y `liberado`). Llama a `aplicar_reporte()`. "Daño en la unidad" pide la unidad y crea un registro para L05. **Extra (IA-3):** un campo "Contalo en una línea" que precarga el formulario usando IA, y el chofer confirma antes de enviar.

**CRITERIOS DE ACEPTACIÓN**
- El formulario tiene tipo (lista), tramo (lista), km (opcional), comentario (opcional) y foto (opcional).
- El chofer Ana reporta un corte y el tramo pasa a **amarillo** en las dos pestañas.
- El chofer Beto lo confirma y el tramo pasa a **rojo**. Si Ana reporta dos veces, sigue en amarillo.
- "Daño en la unidad" crea un registro visible en la ficha de la unidad (DIA-09).
- Con el modo sin señal activo, el reporte va a la cola (lo conecta DIA-08).
- (Extra) IA-3 precarga el formulario a partir del texto libre, y si falla, el formulario manual sigue funcionando.

**TAREAS TÉCNICAS**
- [ ] Armar el formulario con `st.form`
- [ ] Conectarlo con `aplicar_reporte()` y la base
- [ ] Hacer el caso "Daño en la unidad", que va a `guardar_registro()` con origen chofer
- [ ] Guardar la foto en `datos/fotos/`
- [ ] Probar el flujo de dos pestañas del guion
- [ ] (Extra) Agregar el campo de texto libre con IA-3
