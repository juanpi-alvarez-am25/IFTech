**Área:** Backend / Lógica -- **Responsable:** Santino Resch -- **Apoyo:** Bryan Hernandez (clasificación) -- **Estimación:** 3 h -- **Fecha límite:** martes 8, 14:00 (Bryan necesita los registros) -- **Depende de:** PRE-04 -- **Etiquetas:** `prep` `l05` `datos` `nucleo-mvp`

COMO jefe de mantenimiento QUIERO que la app junte los registros dispersos de cada unidad y me diga cuál revisar y por qué PARA detectar las fallas repetidas que hoy no se ven.

**DESCRIPCIÓN**
Armar los datos de demo de 4 unidades en **3 fuentes con formatos distintos a propósito** (así se ve el problema de los registros dispersos), y especificar el puntaje de H10. Cada unidad cuenta una historia para la demo:
- **U-12:** frenos con 3 registros en 6 meses: el checklist dice "ruido al frenar", el chofer dice "frena largo" y el taller dice "cambio pastillas tren del." Es la falla repetida.
- **U-07:** el último checklist no tiene gato ni matafuego. Muestra el faltante de seguridad.
- **U-21:** la VTV vence en 10 días y lleva 17.000 km desde el último servicio.
- **U-03:** está limpia. Sirve de contraste.

**CRITERIOS DE ACEPTACIÓN**
- `datos/unidades.csv`, `datos/registros_checklist.csv`, `datos/registros_chofer.csv` y `datos/registros_taller.txt` (texto libre tipo cuaderno) existen, con unos 25 registros en total.
- 15 registros están etiquetados a mano con su componente en `datos/referencia/registros_gold.csv`.
- `docs/reglas-l05.md` tiene la tabla de puntaje, las bandas y el formato del motivo.
- Hay al menos **10 casos de prueba**, que incluyen: el puntaje esperado de cada una de las 4 unidades, el orden final esperado y que un documento vencido bloquea la salida.

**TAREAS TÉCNICAS**
- [ ] Definir las 4 unidades (patente ficticia, km actual, km del último servicio, documentos)
- [ ] Escribir los registros del checklist en CSV
- [ ] Escribir los registros del chofer como comentarios cortos
- [ ] Escribir el cuaderno del taller en texto libre, con abreviaturas reales del rubro
- [ ] Etiquetar 15 registros con su componente para la evaluación de la IA
- [ ] Especificar el puntaje y los textos de motivo
- [ ] Calcular a mano el puntaje esperado de cada unidad
- [ ] Escribir los casos de prueba
- [ ] Pasarle los registros a Bryan antes del martes 14:00
