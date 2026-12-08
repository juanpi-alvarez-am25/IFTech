**Área:** Backend / Datos -- **Responsable:** Pablo Ruiz Diaz -- **Apoyo:** un ayudante -- **Estimación:** 45 min (9:15 a 10:00) -- **Depende de:** DIA-01, PRE-04, PRE-05, PRE-09 -- **Etiquetas:** `dia-miercoles` `datos` `nucleo-mvp`

COMO desarrollador QUIERO una base de datos con todos los datos de demo cargados con un solo comando PARA que las reglas y las pantallas trabajen con datos reales desde temprano.

**DESCRIPCIÓN**
Implementar `nucleo/modelos.py`, `nucleo/db.py` y `datos/seed.py` según el contrato v1 (se genera con IA a partir de `docs/contrato-datos.md`). El comando `python datos/seed.py` crea `ruta_lista.db` desde cero con los tramos, las rutas, las unidades, los registros y un `ultimo.json` inicial.

**CRITERIOS DE ACEPTACIÓN**
- `python datos/seed.py` crea la base sin errores y se puede correr varias veces (borra y recrea).
- Hay funciones de acceso usadas por todos: `listar_tramos()`, `eventos_vigentes(ahora)`, `guardar_reporte(r)`, `registros_de_unidad(id)` y `guardar_registro(r)`.
- La base guarda las fechas en ISO 8601 y todo pasa por `reloj.ahora()`.
- Está mergeado a `main` antes de las 10:00 y avisado en el grupo.

**TAREAS TÉCNICAS**
- [ ] Generar con IA `modelos.py` (Pydantic) a partir del contrato y revisarlo
- [ ] Escribir `db.py` con las tablas y las funciones de acceso con consultas parametrizadas
- [ ] Escribir `reloj.py` (ahora real más desplazamiento simulado)
- [ ] Escribir `seed.py` que lee `datos/*.csv` y el geojson
- [ ] Hacer un test mínimo: el seed carga N tramos y N unidades
- [ ] Mergear y avisar
