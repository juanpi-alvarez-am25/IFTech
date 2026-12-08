# Cómo funciona Ruta Lista (explicación para el equipo)

Este documento explica qué hace cada parte del código, en qué orden pasan las cosas y qué tarjeta del plan cubre cada archivo. Sirve para entender el proyecto, para corregirlo y para explicarlo en el pitch.

---

## 1. La idea en una frase

Antes de salir, el chofer ve **qué tramos del camino están peligrosos y por qué** (L18), y la base ve **qué camionetas no deberían salir y por qué** (L05). Todo funciona **sin internet en el camión** y **sin depender de la IA**: si la IA falla, hay reglas de respaldo (plan B).

## 2. Cómo correrlo

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/inicio.py      # abre http://localhost:8501
pytest                           # 36 tests
```

No hace falta clave de IA. Sin clave, la app usa la caché y las reglas del plan B, y lo avisa en la barra lateral.

## 3. Las 4 capas

```
datos/noticias.csv ─┐
                    ▼
            servidor/  (extraer → validar → publicar)
                    │   escribe servidor/salida/ultimo.json (estado versionado)
                    ▼
            dispositivo/sync.py  (descarga el estado o usa la copia local si no hay señal)
                    ▼
            app/  (pantallas Streamlit)
                    ▲
            nucleo/  (base de datos, reglas, IA, plan B) ← lo usan todos
```

| Capa | Qué hace | Analogía |
|---|---|---|
| `nucleo/` | La base de datos (esquema de la ficha), las reglas de negocio y la IA | El "cerebro" |
| `servidor/` | Procesa noticias, deja que un humano las apruebe y publica el estado | La oficina de la base |
| `dispositivo/` | Lo que pasa en el celular del chofer: descargar, guardar copia, funcionar sin señal | El celular en el camión |
| `app/` | Las pantallas | Lo que se ve |

La regla más importante: **las pantallas no tienen lógica**. Solo llaman funciones de `nucleo/`, `servidor/` y `dispositivo/`. Si el front se rompe, la lógica sigue andando y los tests lo prueban.

## 4. Archivo por archivo

### `nucleo/` — el cerebro

| Archivo | Qué hace | Tarjeta |
|---|---|---|
| `schema.sql` | Las tablas de la ficha técnica **más** lo que agregamos en el complemento: parámetros, vistas de color de tramo, ruta recomendada y puntaje de unidades. Las reglas viven en SQL (vistas y triggers), así cualquier pantalla las respeta | PRE-04 (Pablo) |
| `semillas.sql` | Datos de demo: tramos de RP7/RP17 con coordenadas, rutas, 4 unidades, choferes, registros, checklist | PRE-05 (Julieta), PRE-09 (Santino) |
| `modelos.py` | Modelos Pydantic: definen qué forma tiene un evento, un reporte o una clasificación. Toda respuesta de la IA pasa por acá; si no cumple, se descarta | PRE-04 |
| `config.py` | Rutas de archivos y variables de entorno (`LLM_PROVEEDOR`, `LLM_API_KEY`, `MODO_DEMO`, `RUTA_DB`) | PRE-11 |
| `db.py` | Abre la base, la crea con las semillas, la reinicia y lee parámetros (`db.param(con, "umbral_gris_horas")`) | PRE-04 |
| `reloj.py` | El "reloj de demo": permite simular que pasaron horas sin esperar | PRE-08 |
| `reglas_l18.py` | Reportes del chofer, confirmaciones y estado de cada tramo (rojo / amarillo / verde / gris) | PRE-08 (Kevin) |
| `reglas_l05.py` | Checklist, registro de daños y ranking de unidades con su motivo | PRE-09 (Santino) |
| `llm.py` | Llama a la IA por HTTP. Si no hay clave o falla, devuelve "no disponible" sin romper nada | PRE-07 (Bryan) |
| `ia.py` | Las 4 tareas de IA. Cada una: arma el prompt → llama a la IA → valida con Pydantic → si falla, usa el plan B. Devuelve siempre de dónde salió el resultado (`llm`, `cache` o `fallback`) | PRE-07 |
| `fallback.py` | Plan B sin IA: palabras clave, detección de km y ruta, ubicación del tramo | PRE-07 |

### `servidor/` — la base

| Archivo | Qué hace | Tarjeta |
|---|---|---|
| `extraer.py` | Lee `datos/noticias.csv`, pasa cada noticia por la IA-1 y guarda los eventos como **no validados** | PRE-06, DIA-03 |
| `validar.py` | Aprobar o rechazar eventos. Solo los aprobados pintan tramos | DIA-03 |
| `publicar.py` | Genera `estado_vN.json` y `ultimo.json`. Solo sube la versión si algo cambió | PRE-12 (Pablo) |
| `prompts/*.txt` | Los 4 prompts versionados (`_v1`). Se cambian sin tocar código | PRE-07 |

### `dispositivo/`

| Archivo | Qué hace | Tarjeta |
|---|---|---|
| `sync.py` | Con señal: descarga `ultimo.json` y guarda una copia. Sin señal: usa la copia y **pasa a gris** los tramos verdes viejos (un verde de hace 13 h ya no es confiable). Los rojos no se borran solos | PRE-12, DIA-08 |

### `app/` — las pantallas

| Pantalla | Para quién | Qué muestra |
|---|---|---|
| **Antes de salir** | Chofer | Elige destino → mapa con colores por tramo, ruta recomendada, resumen del viaje (IA-4) y la referencia de cada dato |
| **Reportar el camino** | Chofer | Botones rápidos o una frase libre ("hay un pozo grande en el km 22 de la 7"), que la IA-3 convierte en reporte |
| **Flota y checklist** | Jefe de base | Ranking de unidades con motivo, checklist y registro de daños (clasificado por la IA-2) |
| **Validar noticias** | Base | Eventos que sacó la IA, con la cita textual, para aprobar o rechazar |
| **Versiones publicadas** | Base / jurado | Historial de versiones del estado: muestra que el sistema es auditable |

`app/comun.py` tiene lo compartido: la barra lateral **Control de demo** (hora, +1 h / +12 h, switch de señal, reiniciar), el mapa y los colores.

## 5. Dónde está la IA (y por qué no es decorativa)

| | Tarea | Entrada → salida | Si falla |
|---|---|---|---|
| IA-1 | Extraer eventos de noticias | texto → `{tipo, ruta, km, tramo, cita}` | Palabras clave + regex de km |
| IA-2 | Clasificar un registro de daño | "ruido en el tren delantero" → `{categoria, gravedad}` | Diccionario de términos |
| IA-3 | Entender un reporte en lenguaje natural | frase del chofer → reporte estructurado | Detecta tipo, ruta y km por reglas |
| IA-4 | Resumen del viaje | estado de los tramos → 3 viñetas con referencias `[ev-001]` | Plantilla fija |

Tres reglas que conviene decir en el pitch:

1. **La IA propone, un humano o una regla decide.** Los eventos de noticias no pintan el mapa hasta que alguien los aprueba.
2. **Todo lo que dice la IA se valida** contra los modelos de `modelos.py` y contra el catálogo de tramos. Si inventa un tramo, se descarta.
3. **Cada pantalla dice de dónde salió el dato** ("Generado por: reglas (sin IA)", "IA", "caché").

Para activar una IA real, poner `LLM_PROVEEDOR` y `LLM_API_KEY` en `.env`.

## 6. Reglas de negocio (de la ficha y su complemento)

**Colores de tramo (L18)**

| Color | Significa |
|---|---|
| Rojo | Peligro confirmado: 2 o más choferes distintos, o una noticia aprobada |
| Amarillo | Un solo reporte, sin confirmar |
| Verde | Alguien pasó y reportó "sin novedad" hace poco |
| Gris | Sin datos recientes (o el verde quedó viejo sin señal) |

Cada evento vence según su tipo (por ejemplo, un corte o una protesta duran 24 h). La ruta recomendada es la que no tiene cortes, con el menor tiempo total.

**Puntaje de unidades (L05)**

- Un **documento vencido** (RTO, seguro) → **la unidad no puede salir**. Es lo único que bloquea.
- Un faltante crítico del checklist (matafuego, botiquín) suma más puntos que uno común, pero **no bloquea**.
- Las fallas repetidas y los daños graves suman puntos. Cada punto tiene su motivo escrito, que se muestra en pantalla.

Todos los números (puntos, horas de vencimiento, umbrales) están en la tabla `parametro`. Se cambian sin tocar código.

## 7. Guion de demo (3 minutos)

1. **Antes de salir** → elegir "Pad LC-12": RP7 km 20-25 en rojo por una noticia aprobada; se ve la referencia `[ev-001]`.
2. **Reportar el camino** → escribir "hay un pozo grande en el km 8 de la 7". La IA (o el plan B) lo ubica en "RP7 km 5-12" → el tramo pasa de gris a **amarillo**.
3. Reportarlo con un segundo chofer → pasa a **rojo** (confirmado por 2 personas).
4. Apagar **Dispositivo con señal** y tocar **+12 h** y **+1 h** → el verde del acceso LC-12 pasa a gris y los rojos siguen. "Sin señal, la app no te miente."
5. **Flota y checklist** → AC456EF no puede salir (RTO vencida). Cargar un daño en texto libre y ver cómo se clasifica.
6. **Versiones publicadas** → cada cambio quedó registrado.

## 8. Qué quedó hecho y qué falta

| Hecho | Falta (para el miércoles) |
|---|---|
| Esquema completo de la ficha + complemento, con reglas en SQL | Cargar los tramos y tiempos reales (hoy son aproximados) |
| Las 4 tareas de IA con validación y plan B | Probar los prompts con una clave real y armar el set de evaluación |
| Publicación versionada y modo sin señal | Fotos de daños (la carpeta `datos/fotos/` existe, falta la pantalla) |
| 5 pantallas funcionando con el panel de demo | Pulir textos y diseño de las pantallas (Fausto) |
| 36 tests (ficha + núcleo) | Identidad por chofer (hoy se elige de una lista, no hay login) |

## 9. Si algo se rompe

| Síntoma | Qué hacer |
|---|---|
| La app muestra datos raros después de probar | Botón **Reiniciar datos de demo** |
| Cambié el esquema y no se ve | `python -m nucleo.db --reiniciar` |
| La IA no responde | Normal sin clave: sigue con el plan B. Revisar `.env` |
| Rompí algo y no sé qué | `pytest`: el test que falla dice qué regla se rompió |

## 10. Correcciones hechas al armar el proyecto

- `test_contrato.py` se borró: era del contrato anterior a la ficha y ya no correspondía. `test_nucleo.py` y `test_ficha.py` lo reemplazan.
- El mapa base pasó a OpenStreetMap; el anterior pedía una clave y mostraba marcas de agua.
- Se revisó la regla de bloqueo: un faltante crítico **no** bloquea la unidad, tal como dice la ficha. Quedó un test que lo verifica.
