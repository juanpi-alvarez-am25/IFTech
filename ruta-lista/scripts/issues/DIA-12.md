**Área:** Producto / QA -- **Responsable:** Juan Alvarez -- **Apoyo:** ayudantes de QA, Pablo Ruiz Diaz (merges) -- **Estimación:** continuo (10:00 a 12:15) -- **Depende de:** todas las DIA del núcleo -- **Etiquetas:** `dia-miercoles` `producto` `nucleo-mvp`

COMO equipo QUIERO probar el guion de la demo de forma continua y respetar los cortes de alcance PARA llegar a las 13:00 con algo que funcione siempre, aunque tenga menos funciones.

**DESCRIPCIÓN**
Desde las 10:00, un ayudante corre el guion de la demo sobre `main` cada 30 minutos y abre issues con la etiqueta `bug`. A las **11:00**, Juan evalúa el punto de corte: si L18 funciona de punta a punta (elegir un tramo, ver el color, abrir la fuente y que un reporte cambie el color), se habilitan DIA-07 y DIA-11. Si no, todos los que puedan se suman a L18. A las **12:00 se congela el código**: solo se aceptan arreglos de bugs del guion.

**CRITERIOS DE ACEPTACIÓN**
- La decisión de las 11:00 se tomó y se comunicó, con su motivo en `docs/cambios.md`.
- A las 12:00 el guion completo corre 3 veces seguidas sin fallar sobre una base recién cargada con `seed.py`.
- Existe el tag `demo-final` en el repo.
- El modo avión (sin wifi) se probó al menos una vez.

**TAREAS TÉCNICAS**
- [ ] Recorrer el guion cada 30 minutos (ayudante de QA)
- [ ] Hacer el triage de bugs con su dueño
- [ ] Evaluar el corte a las 11:00
- [ ] Congelar a las 12:00 y crear el tag
- [ ] Escribir el script `reset_demo.sh`, que corre el seed, el reloj y la caché
- [ ] Hacer la prueba sin internet
