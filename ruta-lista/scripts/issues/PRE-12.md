**Área:** Backend -- **Responsable:** Pablo Ruiz Diaz -- **Apoyo:** Kevin Ouviña -- **Estimación:** 2 h -- **Fecha límite:** martes 8, 18:00 -- **Depende de:** PRE-04 -- **Etiquetas:** `prep` `l18` `nucleo-mvp`

COMO chofer QUIERO seguir viendo el último estado conocido y poder reportar sin señal PARA no quedarme a ciegas justo en los tramos donde no hay cobertura.

**DESCRIPCIÓN**
Especificar el comportamiento de H14: la copia local, la cola de reportes, la antigüedad y la comparación al reconectar. La comparación usa `version` para saber si hubo cambios, e `id` para saber qué eventos son nuevos, cuáles se cerraron y qué tramos cambiaron de color.

**CRITERIOS DE ACEPTACIÓN**
- `docs/modo-sin-senal.md` describe los 3 estados (con señal, sin señal, reconectando) con lo que hace la app en cada uno.
- El algoritmo de comparación está escrito: entra el estado anterior y el nuevo, y sale `{eventos_nuevos, eventos_cerrados, tramos_que_cambiaron: [{tramo, de, a}]}`.
- Los textos exactos de la UI están definidos: *"Sin señal — mostrando datos de hace 3 h 20 min"*, *"2 reportes en cola"*, *"Al reconectar: 1 evento nuevo, 1 cerrado. El Acceso A pasó de verde a rojo"*.
- Hay 5 casos de prueba de la comparación.

**TAREAS TÉCNICAS**
- [ ] Definir el formato de `cache/copia_local.json` (es el último `estado.json` más `descargado_en`)
- [ ] Definir la tabla `cola_local` y la regla de subida, que es en orden y con un id único para no duplicar
- [ ] Escribir el algoritmo de comparación
- [ ] Definir los textos de la UI junto con Fausto
- [ ] Escribir los 5 casos de prueba
