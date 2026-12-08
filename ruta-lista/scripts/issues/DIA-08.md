**Área:** Backend / Front -- **Responsable:** Pablo Ruiz Diaz -- **Apoyo:** Fausto Kegel (textos de la UI) -- **Estimación:** 1 h 15 min (10:45 a 12:00) -- **Depende de:** DIA-03, DIA-05, PRE-12 -- **Etiquetas:** `dia-miercoles` `l18` `nucleo-mvp`

COMO chofer QUIERO ver el último estado conocido y su antigüedad cuando no tengo señal PARA no tomar una decisión creyendo que el dato es actual.

**DESCRIPCIÓN**
Implementar `dispositivo/sync.py` según PRE-12: descarga y copia local de `ultimo.json`, cola de reportes, comparación de versiones, y botón "Simular que pasaron 14 h" (H18).

**CRITERIOS DE ACEPTACIÓN**
- Al activar "Sin señal", la app lee solo `cache/copia_local.json` y muestra *"Sin señal — datos de hace X h"*.
- Los reportes hechos sin señal quedan en cola (*"N reportes en cola"*) y al reconectar se suben en orden y sin duplicar.
- Al reconectar se muestra el resumen: eventos nuevos, eventos cerrados y tramos que cambiaron de color.
- "Simular que pasaron 14 h" pone en gris los tramos sin verificación reciente y respeta el rojo con antigüedad (H9).
- Pasan los 5 tests de comparación de PRE-12.

**TAREAS TÉCNICAS**
- [ ] Escribir `descargar_estado()` y `guardar_copia_local()`
- [ ] Escribir la cola local y `subir_cola()` con ids únicos
- [ ] Escribir `comparar(anterior, nuevo)`
- [ ] Conectar el switch y el botón del reloj en la pantalla
- [ ] Escribir los tests y mergear
