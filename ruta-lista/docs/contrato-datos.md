# Contrato de datos — v1

> **Estado:** borrador v1 en revisión (Kevin y Santino). Se congela después del ensayo del martes (PRE-14).
> **Dueño:** Pablo Ruiz Diaz. **Cambios después de congelar:** PR con la etiqueta `contrato-datos` y aviso a Pablo (H17).

Este documento es la **fuente de verdad**. Hay tres copias que tienen que decir lo mismo:

| Archivo | Para qué | Quién lo usa |
|---|---|---|
| `docs/contrato-datos.md` | Lo lee una persona | Todo el equipo y los ayudantes |
| `nucleo/modelos.py` | Valida en Python con Pydantic v2 | `nucleo/`, `servidor/`, `dispositivo/`, la salida de la IA |
| `nucleo/schema.sql` | Crea las tablas de SQLite | `nucleo/db.py` |

Los ejemplos de `datos/ejemplos/` y el test `tests/test_contrato.py` verifican que las tres copias coincidan. Si cambiás una, corré `pytest tests/test_contrato.py`.

> `modelos.py` y `schema.sql` llevan la etiqueta `requiere-ok-codigo-previo` (H16). Si la organización no permite código previo, se reescriben el miércoles con IA a partir de este documento y se usan los mismos ejemplos para verificar.

---

## 1. Convenciones generales

| Tema | Regla | Ejemplo |
|---|---|---|
| Nombres de campos | `snake_case`, en castellano y sin tildes ni ñ | `km_ultimo_servicio`, `dano_unidad` |
| Fecha y hora | ISO 8601 **con zona horaria**. Sin zona, se rechaza | `2026-12-09T09:12:00-03:00` |
| Fecha sola | `YYYY-MM-DD` | `2026-12-20` |
| Hora actual | Siempre `reloj.ahora()`, nunca `datetime.now()` (H18) | — |
| Kilómetros | Número con decimales, `>= 0` | `41.5` |
| Faltante | `null`. No se usa `""` ni `0` para decir "no hay dato" | `"km": null` |
| Campos extra | Se rechazan. Si hace falta uno nuevo, se cambia el contrato | — |
| Fotos | Ruta relativa dentro de `datos/fotos/` | `datos/fotos/u12-freno.jpg` |
| Booleanos en SQLite | `0` o `1` | — |

### 1.1 Formato de ids

| Entidad | Formato | Ejemplo | Quién lo genera |
|---|---|---|---|
| Tramo | `tramo-` + palabras en minúscula separadas por guion | `tramo-rp7-acceso-a` | Julieta, a mano (PRE-05) |
| Ruta | `ruta-` + destino + variante | `ruta-locacion-a-norte` | A mano, en `datos/rutas.json` |
| Persona | `ch-` + nombre en minúscula | `ch-ana`, `ch-julieta` | A mano |
| Evento | `ev-` + 4 dígitos | `ev-0003` | `nucleo/db.py`, correlativo |
| Reporte | `rep-` + 4 dígitos | `rep-0007` | `nucleo/db.py`, correlativo |
| Unidad | `U-` + número interno (1 a 3 dígitos) | `U-12` | A mano (PRE-09) |
| Registro | `r-` + 4 dígitos | `r-0014` | `nucleo/db.py`, correlativo |
| Checklist | `chk-` + 4 dígitos | `chk-0005` | `nucleo/db.py`, correlativo |

Los ids **nunca se reutilizan**: si un evento se cierra, su id queda. Así el dispositivo puede comparar versiones y saber qué es nuevo o qué desapareció (PRE-12).

---

## 2. Listas cerradas

Ningún campo de esta sección acepta texto libre. La IA tiene que devolver uno de estos valores; si no, el dato va a revisión manual.

### `tipo_evento` (lo que pinta un tramo)

| Valor | Etiqueta en pantalla | `clase` | Vigencia pendiente | Vigencia confirmado | Penalización en ruta |
|---|---|---|---|---|---|
| `corte` | Corte | coyuntural | 24 h | 24 h, se renueva con cada confirmación | Bloqueada |
| `protesta` | Protesta | coyuntural | 24 h | 24 h | Bloqueada |
| `viento` | Viento | coyuntural | 12 h | 12 h | +30 min |
| `lluvia` | Lluvia | coyuntural | 12 h | 12 h | +30 min |
| `nieve` | Nieve | coyuntural | 12 h | 12 h | +30 min |
| `mal_estado` | Tramo en mal estado / bache | estructural | 24 h | 30 días o hasta reparación | +20 min |

Los valores numéricos son supuestos (H8) y viven en `nucleo/config.py`, no acá. Este documento solo fija **qué tipos existen**.

### `tipo_reporte` (lo que elige el chofer)

Son los 6 de `tipo_evento` más estos 3, que **no crean evento**:

| Valor | Etiqueta | Qué hace |
|---|---|---|
| `sin_novedad` | Sin novedad / tramo OK | Renueva la verificación del tramo (permite el verde, H3). Cuenta como liberación de los eventos abiertos del tramo (H5) |
| `liberado` | Liberado / reparado | Se asocia al evento que libera. 1 chofer: `posiblemente_liberado`. 2 choferes distintos: `cerrado` (H5). En un `mal_estado` también cuenta como reparación |
| `dano_unidad` | Daño en la unidad | No toca el tramo. Exige `unidad` y genera un **registro** de L05 con origen `chofer` |

### `clase`
`estructural` · `coyuntural`. Se deriva del tipo (tabla de arriba) y se guarda igual para que la pantalla y las reglas no tengan que recalcularlo. Si no coinciden con el tipo, el dato se rechaza.

**Para qué sirve (H2):** una noticia `coyuntural` vieja no pinta el color de hoy; se muestra en "Antecedentes" con su fecha real. Una noticia `estructural` sí pinta el tramo durante 30 días.

### `estado_evento`

| Valor | Significado | Color que aporta |
|---|---|---|
| `pendiente` | Un solo chofer lo reportó | Amarillo |
| `confirmado` | 2 o más choferes distintos, o una noticia validada | Rojo |
| `posiblemente_liberado` | Estaba confirmado y 1 chofer dijo `liberado` o `sin_novedad` | Amarillo |
| `cerrado` | 2 choferes distintos lo liberaron, o hubo reparación, o se descartó | Ninguno |
| `vencido` | Pasó `vence` sin cerrarse | Ninguno (si es noticia coyuntural, queda como antecedente) |

Transiciones válidas (las implementa `nucleo/reglas_l18.py`, PRE-08):

```
pendiente ──(2.º chofer distinto, mismo tipo, ≤2 km)──▶ confirmado
pendiente ──(pasa vence)──────────────────────────────▶ vencido
confirmado ──(1 liberación)───────────────────────────▶ posiblemente_liberado
confirmado ──(pasa vence)─────────────────────────────▶ vencido
posiblemente_liberado ──(2.ª liberación distinta)─────▶ cerrado   (motivo: liberado_por_choferes)
posiblemente_liberado ──(nueva confirmación)──────────▶ confirmado (se vacían las liberaciones)
cualquiera ──(validador lo descarta)──────────────────▶ cerrado   (motivo: descartado)
```

### `motivo_cierre`
`liberado_por_choferes` · `reparacion` · `descartado`. Obligatorio si y solo si `estado = cerrado`.

### `origen` del evento
`noticia` · `chofer`.

### `componente` (8 valores, L05)

| Valor | Etiqueta | Palabras típicas (para `fallback.py`) |
|---|---|---|
| `frenos` | Frenos | pastillas, freno, frena largo, disco, cinta |
| `neumaticos` | Neumáticos | cubierta, goma, pinchadura, rueda, presión |
| `luces` | Luces | faro, luz, giro, baliza, lámpara |
| `hidraulica` | Hidráulica | pérdida de aceite hidráulico, manguera, bomba, grúa |
| `carroceria` | Carrocería | abolladura, puerta, parabrisas, espejo, chapa |
| `motor` | Motor | temperatura, aceite de motor, correa, no arranca, humo |
| `equipamiento_seguridad` | Equipamiento de seguridad | matafuego, botiquín, gato, llave de ruedas, rueda de auxilio, balizas |
| `documentacion` | Documentación | VTV, seguro, cédula, habilitación |

### `origen_registro`
`checklist` · `chofer` · `taller`.

### `estado_registro`
`abierto` · `cerrado`.

### `componente_origen` (quién decidió el componente, H12)
`manual` (lo eligió una persona) · `ia` (IA-2) · `fallback` (reglas por palabras clave). Si el componente es `null` (sin clasificar), `componente_origen` también es `null`.

### `naturaleza` del registro
`falla` · `mantenimiento`. La da IA-2. Un mantenimiento programado **no** cuenta para "falla repetida" (PRE-09).

### Otras listas cortas
- `superficie`: `asfalto` · `ripio` · `tierra`
- `tipo_documento`: `vtv` · `seguro` · `habilitacion` · `otro`
- `rol` de persona: `chofer` · `jefe`
- Ítems del checklist (los 7, siempre todos): `rueda_auxilio`, `gato`, `llave_ruedas`, `botiquin`, `matafuego`, `documentacion`, `repuestos_basicos`

---

## 3. Entidades de L18

### 3.1 Tramo
Un pedazo de camino con estado propio. Se carga una vez en `datos/tramos.geojson` (PRE-05). **El color no se guarda**: se calcula cada vez con `estado_tramos()`.

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `id` | texto | Sí | Formato `tramo-…` | `tramo-rp7-acceso-a` |
| `nombre` | texto | Sí | Hasta 200 caracteres | `RP7 — Acceso Locación A` |
| `ruta_vial` | texto | Sí | Ruta del mundo real | `RP7` |
| `km_inicio` | número | Sí | `>= 0` | `38` |
| `km_fin` | número | Sí | Mayor que `km_inicio` | `45` |
| `superficie` | lista | Sí | `superficie` | `ripio` |
| `geometria` | GeoJSON | Sí | `LineString`, mínimo 2 puntos, `[longitud, latitud]` | ver ejemplo |

> En el documento original el campo se llamaba `ruta`. Se renombró a `ruta_vial` para no confundirlo con la entidad **Ruta** (H1).

Ejemplo: [`datos/ejemplos/tramo.json`](../datos/ejemplos/tramo.json)

```json
{
  "id": "tramo-rp7-acceso-a",
  "nombre": "RP7 — Acceso Locación A",
  "ruta_vial": "RP7",
  "km_inicio": 38,
  "km_fin": 45,
  "superficie": "ripio",
  "geometria": { "type": "LineString",
    "coordinates": [[-68.812, -38.402], [-68.790, -38.381], [-68.771, -38.366]] }
}
```

En `tramos.geojson` cada tramo es un `Feature`: la geometría va en `geometry` y el resto de los campos en `properties`. `nucleo/db.py` lo convierte a este formato al cargar.

### 3.2 Ruta (nueva, H1)
Un camino precalculado hacia un destino, armado como lista ordenada de tramos.

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `id` | texto | Sí | Formato `ruta-…` | `ruta-locacion-a-norte` |
| `destino` | texto | Sí | Las rutas con el mismo destino compiten entre sí | `Locación A` |
| `nombre` | texto | Sí | | `Por RP7 y acceso norte` |
| `tramos` | lista de ids de tramo | Sí | En orden de viaje, sin repetir, mínimo 1 | `["tramo-rp7-anelo", "tramo-rp7-acceso-a"]` |
| `tiempo_base_min` | entero | Sí | Minutos sin incidentes, entre 1 y 1440 | `95` |

Para la demo: 2 destinos × 2 rutas en `datos/rutas.json` (una lista de rutas). Ejemplo: [`ruta.json`](../datos/ejemplos/ruta.json)

### 3.3 Persona (chofer o jefe)
El selector "Soy:" (H6, H19). Sin login.

| Campo | Tipo | Oblig. | Ejemplo |
|---|---|---|---|
| `id` | texto `ch-…` | Sí | `ch-ana` |
| `nombre` | texto | Sí | `Ana (chofer)` |
| `rol` | `chofer` \| `jefe` | Sí | `chofer` |

El integrante que valida noticias (Julieta) también es una persona (`ch-julieta`, rol `jefe`), así `revisado_por` apunta a alguien que existe.

### 3.4 Reporte
Lo que manda un chofer desde el formulario. Es **un dato crudo**: nunca se edita. Las reglas lo convierten en un evento nuevo, en una confirmación o liberación de un evento existente, o en un registro de L05.

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `id` | texto `rep-NNNN` | Sí | | `rep-0007` |
| `chofer_id` | id de persona | **Sí** (H4) | Sin chofer no se puede contar confirmaciones distintas | `ch-beto` |
| `tramo` | id de tramo | Sí | Se elige de la lista, sin GPS | `tramo-rp7-acceso-a` |
| `tipo` | `tipo_reporte` | Sí | | `corte` |
| `km` | número | No | Si se carga, se usa en la regla de ≤ 2 km | `41.5` |
| `fecha` | fecha y hora | Sí | Momento en que el chofer lo cargó, aunque haya quedado en cola | `2026-12-09T09:12:00-03:00` |
| `comentario` | texto | No | Hasta 2000 caracteres | `Piquete, no dejan pasar camiones` |
| `foto` | ruta | No | `datos/fotos/…` | `null` |
| `unidad` | id de unidad | Solo si `dano_unidad` | | `U-12` |
| `evento_id` | id de evento | No | Lo completan las reglas. Siempre `null` en `sin_novedad` y `dano_unidad` | `ev-0003` |
| `texto_original` | texto | No | La frase libre, si el formulario lo precargó IA-3 | `Piquete en la 7 a la altura del km 41, no se pasa` |

Ejemplos: [`reporte.json`](../datos/ejemplos/reporte.json), [`reporte_dano_unidad.json`](../datos/ejemplos/reporte_dano_unidad.json)

**Regla de coincidencia (H4)**, para saber si un reporte confirma un evento existente: mismo `tramo`, mismo `tipo`, el evento sigue vigente (`pendiente`, `confirmado` o `posiblemente_liberado`), el `chofer_id` no está ya en `confirmaciones` y, si los dos tienen `km`, la diferencia es ≤ 2 km. Si no coincide con ninguno, se crea un evento nuevo `pendiente`.

### 3.5 Evento
Algo que afecta a un tramo. Puede venir de **una noticia validada** o de **uno o más reportes de choferes** agrupados.

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `id` | texto `ev-NNNN` | Sí | | `ev-0003` |
| `tramo` | id de tramo | Sí | Tiene que existir en el catálogo | `tramo-rp7-acceso-a` |
| `km` | número | No | | `41` |
| `tipo` | `tipo_evento` | Sí | | `corte` |
| `clase` | `clase` | **Sí** (H2) | Coincide con el tipo | `coyuntural` |
| `origen` | `noticia` \| `chofer` | Sí | | `chofer` |
| `estado` | `estado_evento` | Sí | | `confirmado` |
| `confirmaciones` | lista de ids de persona | Sí (puede estar vacía) | **Lista de choferes distintos, no un número** (H4). Vacía si es noticia. `pendiente` = 1; `confirmado` de chofer = 2 o más | `["ch-ana", "ch-beto"]` |
| `liberaciones` | lista de ids de persona | Sí (puede estar vacía) | Choferes distintos que dijeron `liberado` o `sin_novedad` (H5) | `[]` |
| `reportes` | lista de ids de reporte | Sí (puede estar vacía) | Trazabilidad: qué reportes lo formaron | `["rep-0006", "rep-0007"]` |
| `fecha_evento` | fecha y hora | Sí | Cuándo pasó (no cuándo se cargó) | `2026-12-09T09:05:00-03:00` |
| `vence` | fecha y hora | Sí | Posterior a `fecha_evento`. Se calcula con la vigencia del tipo | `2026-12-10T09:12:00-03:00` |
| `url_fuente` | URL | Si es noticia | **La copia el sistema de la entrada, nunca la IA** | `https://www.rionegro.com.ar/…` |
| `fecha_publicacion` | fecha y hora | Si es noticia | Fecha real de la nota (H2) | `2026-11-25T08:30:00-03:00` |
| `cita_textual` | texto | Si es noticia | Frase literal de la nota. Se verifica que aparezca en el texto original | `el tramo de ripio entre el kilómetro 20 y 25…` |
| `foto` | ruta | No | | `null` |
| `validado` | booleano | Sí | Una noticia solo se publica si es `true` (H13). En eventos de chofer queda `false`: los valida la regla de 2 choferes | `true` |
| `revisado_por` | id de persona | Si es noticia validada | Quién la aprobó en "Validar eventos" | `ch-julieta` |
| `motivo_cierre` | `motivo_cierre` | Solo si `cerrado` | | `null` |

Ejemplos: [`evento_chofer.json`](../datos/ejemplos/evento_chofer.json), [`evento_noticia.json`](../datos/ejemplos/evento_noticia.json)

**Antecedentes (H2):** no hay un campo aparte. Un evento con `origen = noticia`, `clase = coyuntural` y `estado = vencido` se muestra en la sección "Antecedentes" del panel del tramo con su `fecha_publicacion` real. No pinta color.

**Última verificación del tramo (H3):** tampoco es un campo. Se calcula como la fecha más reciente entre los reportes del tramo (de cualquier tipo, incluido `sin_novedad`). Si supera 12 h, el tramo va a gris, salvo que tenga rojo (H9).

**En SQLite:** `confirmaciones` y `liberaciones` se guardan como filas de `evento_choferes` con clave primaria `(evento_id, chofer_id, rol)`. La propia base impide que el mismo chofer confirme dos veces. `reportes` se obtiene con `SELECT id FROM reportes WHERE evento_id = ?`.

### 3.6 Estado publicado (`estado.json` y `ultimo.json`)
Lo que publica el servidor (`servidor/publicar.py`) y descarga el dispositivo.

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `contrato` | texto | Sí | Siempre `"v1"`. Si el dispositivo recibe otro valor, avisa y no lo usa | `v1` |
| `version` | entero | Sí | `>= 1`. Sube en 1 cada vez que se publica | `14` |
| `generado` | fecha y hora | Sí | Momento de publicación. Con esto se calcula "dato de hace X h" | `2026-12-09T09:15:00-03:00` |
| `eventos` | lista de eventos | Sí | Ids sin repetir. **Solo noticias validadas** y eventos de chofer. Incluye los vencidos coyunturales de noticia para que el dispositivo muestre los antecedentes | ver ejemplo |

- Archivos: `servidor/salida/estado_2026-12-09T0915.json` (histórico) y `servidor/salida/ultimo.json` (copia del último). El plan B del LLM es un `ultimo.json` ya generado en el repo.
- Comparación al reconectar (PRE-12): si `version` es igual, no hay cambios. Si es distinta, se comparan los `id` para listar eventos **nuevos** (id que no estaba), **cerrados** (id que estaba vigente y ahora está `cerrado` o `vencido`, o ya no aparece) y **tramos que cambiaron de color**.

Ejemplo con 4 eventos (estructural confirmado, antecedente vencido, corte confirmado y viento pendiente): [`estado.json`](../datos/ejemplos/estado.json)

---

## 4. Entidades de L05

### 4.1 Unidad

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `id` | texto `U-N` | Sí | Número interno | `U-12` |
| `patente` | texto | Sí | Formato viejo `ABC123` o Mercosur `AB123CD`, en mayúsculas, única | `AB123CD` |
| `descripcion` | texto | Sí | Modelo e interno | `Camioneta 4x4 Hilux — interno 12` |
| `km_actual` | entero | Sí | `>= 0` | `182000` |
| `km_ultimo_servicio` | entero | Sí | `<= km_actual` | `165000` |
| `fecha_ultimo_servicio` | fecha | No | | `2026-08-20` |
| `km_por_dia` | número | No | Solo para estimar el próximo servicio (H11, opcional) | `160` |
| `documentos` | lista de `{tipo, vence, detalle}` | Sí (puede estar vacía) | `tipo` de la lista; `vence` fecha | `[{"tipo": "vtv", "vence": "2026-12-20", "detalle": null}]` |

Ejemplo: [`unidad.json`](../datos/ejemplos/unidad.json)

### 4.2 Registro (historial de la unidad)
Cada dato suelto sobre una unidad, venga de donde venga. Es lo que permite encontrar la **falla repetida**.

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `id` | texto `r-NNNN` | Sí | | `r-0014` |
| `unidad` | id de unidad | Sí | | `U-12` |
| `origen` | `origen_registro` | Sí | | `taller` |
| `fecha` | fecha | Sí | | `2026-10-02` |
| `texto_original` | texto | Sí | **Lo que escribió la persona, sin tocar.** Es la entrada de IA-2 | `cambio pastillas tren delantero, discos al limite` |
| `componente` | `componente` | Sí (puede ser `null`) | `null` = sin clasificar, va a revisión manual y no suma puntaje | `frenos` |
| `componente_origen` | `componente_origen` | Sí (puede ser `null`) | **Nuevo (H12).** Va junto con `componente`: los dos o ninguno | `ia` |
| `naturaleza` | `falla` \| `mantenimiento` | No | Lo da IA-2 | `falla` |
| `resumen` | texto | No | Una línea, lo da IA-2 | `Cambio de pastillas delanteras; discos al límite` |
| `estado` | `estado_registro` | Sí | `abierto` suma "daño abierto" en el puntaje | `cerrado` |
| `foto` | ruta | No | | `null` |
| `chofer_id` | id de persona | Si `origen = chofer` | | `null` |
| `referencia` | `rep-NNNN` o `chk-NNNN` | Si `origen = checklist` | Qué reporte o checklist lo generó | `null` |

> En el documento original se llamaba `descripcion`. Se separó en `texto_original` (lo que se escribió) y `resumen` (lo que dice la IA), para poder mostrar los dos y auditar la clasificación.

Ejemplos: [`registro.json`](../datos/ejemplos/registro.json), [`registro_checklist.json`](../datos/ejemplos/registro_checklist.json)

**Cómo se crean los registros:**
- Reporte `dano_unidad` → registro con `origen = chofer`, `chofer_id`, `referencia = rep-…`, `texto_original = comentario`. Lo clasifica IA-2.
- Cada ítem en `false` de un checklist → registro con `origen = checklist`, `referencia = chk-…` y `componente` fijo (`documentacion` para el ítem `documentacion`, `equipamiento_seguridad` para los demás) con `componente_origen = manual`. No hace falta IA.
- Cuaderno del taller (`datos/registros_taller.csv`) → registro con `origen = taller`. Lo clasifica IA-2 o `fallback.py`.

### 4.3 Checklist pre-viaje (nueva)

| Campo | Tipo | Oblig. | Regla | Ejemplo |
|---|---|---|---|---|
| `id` | texto `chk-NNNN` | Sí | | `chk-0005` |
| `unidad` | id de unidad | Sí | | `U-12` |
| `chofer_id` | id de persona | Sí | | `ch-ana` |
| `fecha` | fecha y hora | Sí | | `2026-12-09T07:30:00-03:00` |
| `items` | objeto `{item: booleano}` | Sí | **Exactamente los 7 ítems** de la lista. `true` = está, `false` = falta | ver ejemplo |
| `observaciones` | texto | No | | `El matafuego quedó en la base` |

Ejemplo: [`checklist.json`](../datos/ejemplos/checklist.json). Para el puntaje solo cuenta **el último checklist** de cada unidad (PRE-09). En SQLite cada ítem es una columna `0/1`.

---

## 5. Validaciones que hace el código

Todas están en `nucleo/modelos.py` y probadas en `tests/test_contrato.py`:

1. Ids con el formato de la sección 1.1.
2. Fechas y horas con zona horaria.
3. Campos desconocidos rechazados.
4. `clase` coherente con `tipo`.
5. Evento de chofer `pendiente` con exactamente 1 confirmación; `confirmado` con 2 o más; sin choferes repetidos.
6. Evento de noticia con `url_fuente`, `cita_textual` y `fecha_publicacion`, sin confirmaciones, y con `revisado_por` si está validado.
7. `motivo_cierre` si y solo si `cerrado`; cierre por choferes con 2 liberaciones.
8. `estado.json` sin ids repetidos y sin noticias no validadas.
9. Reporte `dano_unidad` con `unidad`.
10. `componente` y `componente_origen` juntos; componente dentro de los 8 valores.
11. Checklist con los 7 ítems exactos.

Lo que **no** valida el modelo (porque necesita la base) y queda para `nucleo/db.py` o las reglas: que el tramo, la unidad y el chofer existan; que `km` esté entre `km_inicio` y `km_fin` del tramo; y que `vence` sea igual a `fecha_evento` + vigencia del tipo.

---

## 6. Cómo usarlo

```python
from nucleo.modelos import Reporte, TipoReporte, validar

reporte = Reporte.model_validate(datos_del_formulario)   # lanza ValidationError si no cumple
estado = validar("estado", json.load(open("ultimo.json")))
```

Para la salida de la IA: `llm.completar_json(prompt, esquema=Evento)` valida con estos mismos modelos. Si no valida, se reintenta una vez y después va a revisión manual (plan de IA, regla 1).

```bash
pip install "pydantic>=2.7" pytest
pytest tests/test_contrato.py      # 28 tests: ejemplos válidos, casos inválidos y schema.sql
```

---

## 7. Cambios respecto del documento del proyecto (sección 7)

| Cambio | Motivo |
|---|---|
| Nueva entidad **Ruta** | H1, rutas alternativas en el núcleo |
| Nueva entidad **Reporte**, separada de Evento, con `chofer_id` | H4: sin chofer no hay confirmaciones distintas |
| Nuevos tipos de reporte `sin_novedad` y `liberado` | H3 (verde con dato reciente) y H5 (salir del rojo) |
| Nuevo campo `clase` (`estructural` / `coyuntural`) | H2, noticias viejas como antecedentes |
| `confirmaciones` pasa de número a **lista de choferes**, y se suma `liberaciones` | H4, H5 |
| Nuevos estados `posiblemente_liberado` y `cerrado`, y `motivo_cierre` | H5 |
| `cita_textual`, `fecha_publicacion` y `revisado_por` en eventos de noticia | Plan de IA regla 3, H2 y H13 |
| `km` pasa a opcional | El chofer no siempre sabe el km |
| Tipo `bache` pasa a `mal_estado`, y se suma `nieve` | Un solo tipo estructural; la nieve es real en la zona |
| `ruta` del tramo pasa a `ruta_vial` | No confundir con la entidad Ruta |
| `descripcion` del registro se separa en `texto_original` y `resumen`; nuevos `componente_origen` y `naturaleza` | H12, IA-2 auditable |
| Nueva entidad **Checklist** | Sección 5.2 del proyecto, faltantes del puntaje |
| Nueva entidad **Persona** | H6 y H19, selector "Soy:" |
| Ids con 4 dígitos (`ev-0001`) y `contrato: "v1"` en `estado.json` | Orden estable y detección de versiones incompatibles |

---

## 8. Revisión y congelamiento

- [ ] Kevin Ouviña revisó L18 (tramo, ruta, reporte, evento, estado) contra las reglas de PRE-08.
- [ ] Santino Resch revisó L05 (unidad, registro, checklist) contra el puntaje de PRE-09.
- [ ] Bryan Hernandez confirmó que la salida de IA-1 e IA-2 entra en `Evento` y `Registro`.
- [ ] Ensayo del martes (PRE-14) corrido sin cambios al contrato.
- [ ] Marcado como **v1 congelada** (cambiar la línea "Estado" del principio).
