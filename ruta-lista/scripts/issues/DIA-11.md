**Área:** IA -- **Responsable:** Bryan Hernandez -- **Apoyo:** Fausto Kegel (pantalla) -- **Estimación:** 45 min (11:15 a 12:00) -- **Depende de:** corte de las 11:00 aprobado, DIA-04, DIA-07 (si existe) -- **Etiquetas:** `dia-miercoles` `ia` `l18` `extra-condicionado`

COMO chofer QUIERO un resumen de 3 líneas de lo que me espera antes de entrar al acceso PARA prepararme sin tener que leer todo el panel.

**DESCRIPCIÓN**
Implementar IA-4: se le pasa al modelo **solo** el estado calculado por las reglas (color, motivos y eventos con id), y debe devolver 3 líneas que citan los ids usados. El sistema verifica que cada id citado exista. Si no, se muestra un resumen armado con una plantilla fija. La IA **no decide el color**, solo lo explica.

**CRITERIOS DE ACEPTACIÓN**
- En el panel del tramo o en la ruta aparece "Antes de entrar" con 3 líneas y las referencias a los eventos.
- Todo id citado existe. Si alguno no existe, se descarta la respuesta y se usa la plantilla.
- Funciona desde la caché para los tramos de la demo.

**TAREAS TÉCNICAS**
- [ ] Ajustar `prompts/briefing_v0.md` a v1
- [ ] Escribir la función `briefing(tramo_id)` con la verificación de ids
- [ ] Escribir la plantilla de respaldo sin IA
- [ ] Integrarlo al panel
