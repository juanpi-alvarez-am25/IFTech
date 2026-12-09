# Producto: problema, usuarios y caso de uso

> Responsable: Juan Alvarez. Apoyo: Julieta Fernandez. Tarjeta: problema, usuario, caso de uso y pitch.
> Todo lo que está acá es una **hipótesis respaldada** (AOG + notas periodísticas), no un dato medido. Se presenta así en el pitch.

---

## 1. El problema (5 líneas)

Los camiones que abastecen las locaciones de Vaca Muerta (arena, agua, equipos, crudo y personal) salen sin saber en qué estado está el tramo de ingreso hoy.
La decisión de por dónde entrar se toma sobre la marcha, con llamadas y grupos de WhatsApp, sin saber qué tan vieja es la información.
Cuando un tramo está cortado, con piquete o intransitable, el camión llega, espera horas o vuelve: viaje perdido, chofer expuesto y locación sin insumo.
A la vez, las unidades salen con fallas que ya estaban anotadas en papeles distintos (checklist, chofer, taller) que nadie cruza.
**Ruta Lista** junta esa información dispersa y le dice al jefe de logística qué tramo verificar y qué unidad revisar antes de despachar.

---

## 2. Usuarios

| | Usuario principal | Usuario secundario |
|---|---|---|
| **Quién** | Jefe/a de logística o despachante de la empresa de transporte o de la operadora | Chofer de camión (arena, agua, equipo, personal) |
| **Qué decide** | Qué unidad sale, por qué ruta y a qué hora | Si entra, espera o toma la alternativa; qué reporta |
| **Dolor concreto** | No sabe si la información del tramo es de hoy o de ayer. Se entera del corte cuando el camión ya está parado. Las fallas repetidas de una unidad están en 3 lugares distintos | Llega a un tramo cortado sin aviso. Maneja una unidad con un problema que ya se había reportado. Pierde horas parado, a veces sin señal |
| **Qué necesita** | Un mapa con colores confiables y la antigüedad de cada dato, una ruta recomendada y una lista de unidades a revisar con el motivo | Reportar en un toque (aunque no tenga señal) y ver antes de salir un resumen claro del tramo |
| **Pantalla en la app** | Mapa + ruta recomendada + panel L05 | Formulario de reporte + briefing antes del ingreso |

---

## 3. Caso de uso narrado (6 pasos)

**Lunes 6:00. Base de una transportista en Añelo.**

1. **El jefe abre Ruta Lista** para despachar 3 camiones con arena a la Locación A. El mapa muestra el tramo de acceso principal en **amarillo**: un chofer reportó un piquete a las 5:20, todavía sin confirmar. La alternativa está en **verde**, verificada hace 1 h por otro chofer con "Sin novedad".
2. **Un segundo chofer confirma el piquete** desde la ruta a las 6:05. El tramo pasa a **rojo** al instante y la ruta recomendada cambia sola a la alternativa: +25 min, dentro de los 45 min aceptables.
3. **El jefe mira el panel de unidades (L05).** La unidad AB-123 aparece en "Revisar antes del próximo viaje" con el motivo *"Frenos: 3 registros en 6 meses (checklist, chofer y taller)"*. La IA unió los tres textos distintos ("ruido al frenar", "frena largo", "cambio pastillas tren delantero") en el mismo componente.
4. **Decide:** salen 2 camiones por la ruta alternativa y AB-123 **no sale** hasta que el taller revise frenos; se reemplaza por otra unidad.
5. **El chofer, antes de entrar**, lee el briefing de 3 líneas: *"Ruta principal cortada por piquete en km 40 (eventos #12 y #13). Tomá la alternativa por RP 17. Último dato: hace 10 min."* En mitad del camino se queda sin señal: la app sigue mostrando la copia local con la etiqueta "dato de hace X min" y guarda sus reportes en cola.
6. **A las 9:30 dos choferes reportan "Liberado"**. El tramo vuelve a verde, la cola sin señal se sube al recuperar cobertura y el jefe despacha la siguiente tanda por el acceso principal.

---

## 4. Decisiones que la herramienta permite tomar

| Decisión | Con qué información | Módulo |
|---|---|---|
| "Entro por esta ruta o por la alternativa" | Color del tramo, antigüedad del dato, tiempo penalizado de cada ruta | L18 + rutas |
| "Espero" | Tramo en amarillo o rojo con vigencia corta (viento, lluvia) y alternativa por encima del tiempo extra aceptable | L18 |
| "Mando a alguien a verificar antes de despachar" | Tramo en gris (sin verificar hace más de 12 h) | L18 |
| "Esta unidad no sale hasta revisar frenos" | Puntaje L05 mayor o igual a 60 con motivo | L05 |
| "Esta unidad no sale: documento vencido" | Documento vencido (bloqueo automático) | L05 |
| "Revisar en el próximo servicio" | Puntaje L05 entre 30 y 59 | L05 |

---

## 5. Resultado esperado

- **Menos viajes que llegan a un tramo cortado**: el corte se ve antes de salir, no en la ruta.
- **Menos horas de camión parado** esperando a que se libere un tramo sin alternativa evaluada.
- **Unidades revisadas antes de fallar**: la falla repetida se detecta cruzando registros dispersos.
- **Información con fecha**: cada color dice de cuándo es el dato. Nadie decide con información vieja sin saberlo.

> No prometemos porcentajes. Si un jurado pregunta "cuánto ahorra", la respuesta honesta es: *"lo que medimos es si el camión se entera antes de salir; el ahorro depende de cuántos viajes hoy llegan a un corte, y eso es lo primero que mediríamos en un piloto"*.

---

## 6. Antes / después (frases para el pitch)

1. **Antes:** el chofer se entera del piquete cuando ya está en la fila. **Después:** el jefe lo ve en rojo antes de despachar y la ruta cambia sola.
2. **Antes:** "¿alguien sabe cómo está la 7?" en un grupo de WhatsApp, sin saber de cuándo es la respuesta. **Después:** cada tramo dice su color y "dato de hace 10 min".
3. **Antes:** los frenos de la AB-123 estaban anotados en tres papeles que nadie cruzó. **Después:** la IA los une y la unidad no sale hasta que la revisen.

---

## 7. Fuentes que respaldan el problema

> **TODO (Julieta, coordinar con la tarjeta del corpus de noticias para no duplicar):** abrir cada nota, copiar el link exacto y la fecha de publicación. No se pone ningún link que no se haya abierto y leído. Si una fuente no se encuentra, se reemplaza.

| # | Fuente | Qué respalda | Link | Fecha |
|---|---|---|---|---|
| 1 | Charla en la AOG Neuquén: *"Faltan mejoras en la logística de los viajes de camiones por rutas que no están en condiciones."* | Origen del problema, contado por la industria | — (presencial, citar evento y año) | TODO |
| 2 | Nota sobre la **emergencia vial** declarada por Neuquén en las rutas a Vaca Muerta (RP 7 entre Añelo y San Patricio del Chañar): controles cada 10 km, máximo 80 km/h, restricción a camiones en horario pico. Buscar en LM Neuquén o Río Negro | Las rutas están saturadas y el Estado ya lo reconoce | TODO | TODO |
| 3 | Nota sobre el **estado crítico de la RN 151** o el **bacheo en RP 7 entre Tratayén y Añelo**, con recomendación de Vialidad de evitar el tramo | Tramos en mal estado que obligan a desviar | TODO | TODO |
| 4 (opcional) | Nota sobre un **corte o piquete** en accesos a yacimientos (RP 7, RP 17 o RP 51) | Cortes que frenan camiones | TODO | TODO |

Búsquedas sugeridas: `emergencia vial ruta 7 Añelo camiones`, `ruta 151 estado crítico Vialidad`, `corte ruta 7 Vaca Muerta piquete`.

---

## 8. Dudas abiertas

Se cruzan con la tarjeta de confirmar reglas con la organización y los mentores. Cada respuesta se anota en `respuestas-organizacion.md`.

| # | Duda | A quién | Qué cambia según la respuesta |
|---|---|---|---|
| D1 | ¿El usuario principal es la transportista o la operadora? | Mentor de Logística | El lenguaje del pitch y quién ve el panel L05 |
| D2 | ¿Los umbrales de 12 h y 24 h tienen sentido para cortes y clima? | Mentor de Logística | `nucleo/config.py` (H8) |
| D3 | ¿Cuánto tiempo extra acepta una transportista antes de esperar? (supuesto: 45 min) | Mentor de Logística | Recomendación de ruta |
| D4 | ¿Qué documentos de la unidad bloquean la salida? (VTV, seguro, habilitación de carga) | Mentor de Logística | Reglas de L05 (H10, H11) |
| D5 | ¿Hay zonas sin señal reales en los accesos? ¿Cuánto duran? | Mentor de Logística | Peso del modo sin señal en el pitch |
| D6 | ¿Se permite llevar código hecho antes del miércoles? | Organización | Si se usa o se reescribe el código previo (H16) |
| D7 | ¿Qué proveedor de IA está permitido y si hay internet estable? | Organización | Proveedor y plan B sin IA |
| D8 | ¿Qué pesa más para el jurado: impacto, viabilidad o demo funcionando? | Organización | Orden y tiempo de cada bloque del pitch |
