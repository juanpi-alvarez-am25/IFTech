> **Versión unificada con usuarios y roles:** empezá por [LEEME.md](LEEME.md) (cómo ejecutarla, usuarios de demo y qué cambió). Lo que sigue es la documentación original del proyecto.

# Ruta Lista

> Convertimos el riesgo de la ruta y el estado de la unidad en una decisión **antes de salir** y **antes de entrar**.

Proyecto para la **Hackathon IA en Oil & Gas — Polo Tecnológico Neuquén**  vertical **Logística**.

| | |
|---|---|
| **Desafío núcleo** | **L18** — Qué tramo hay que verificar antes del ingreso |
| **Desafío complemento** | **L05** — Qué unidad revisar antes del próximo servicio |
| **Extra condicionado** | **L10** — Vencimiento de documentos y certificados (como regla dentro de L05) |
| **Stack** | Python · Streamlit · folium · SQLite · Pydantic · API de LLM (Gemini o Groq) |
| **Estado** | MVP de hackathon: datos de demostración curados, "sin señal" y "tiempo real" simulados |

---

## Índice

1. [El problema](#1-el-problema)
2. [La solución](#2-la-solución)
3. [Funcionalidades](#3-funcionalidades)
4. [Cómo usamos la IA](#4-cómo-usamos-la-ia)
5. [Arquitectura](#5-arquitectura)
6. [Estructura del repositorio](#6-estructura-del-repositorio)
7. [Instalación](#7-instalación)
8. [Cómo correrlo](#8-cómo-correrlo)
9. [Reglas del negocio](#9-reglas-del-negocio)
10. [Modelo de datos](#10-modelo-de-datos)
11. [Configuración](#11-configuración)
12. [Tests y evaluación de la IA](#12-tests-y-evaluación-de-la-ia)
13. [Guion de demo](#13-guion-de-demo)
14. [Limitaciones y honestidad de los datos](#14-limitaciones-y-honestidad-de-los-datos)
15. [Próximos pasos](#15-próximos-pasos)
16. [Cómo trabajamos (contribución)](#16-cómo-trabajamos-contribución)
17. [Equipo](#17-equipo)
18. [Fuentes y licencias](#18-fuentes-y-licencias)

---

## 1. El problema

Los camiones que abastecen las locaciones de Vaca Muerta (crudo, arena, equipos y personal) circulan por rutas y accesos en mal estado y sufren interrupciones frecuentes: viento, lluvia, nieve, protestas y cortes.

- **Rutas:** la decisión de por dónde entrar se toma sobre la marcha, con llamadas y el criterio del chofer. Nadie sabe qué tan actual es la información que tiene.
- **Unidades:** las fallas repetidas quedan fuera del mantenimiento porque **los registros están dispersos** entre el checklist del chofer, el reporte de daños y el cuaderno del taller. Nadie los junta.

| Actor | Dolor |
|---|---|
| Jefes de logística / operaciones | Entregas demoradas, costos de demora sin registrar, poca visibilidad de lo que pasa en ruta |
| Conductores | Rutas complicadas con unidades sin el equipamiento mínimo (rueda de auxilio, gato, botiquín) |
| HSE | Riesgo de accidentes e incidentes con el vehículo o la carga |
| Taller / mantenimiento | Fallas repetidas que no se ven porque están en registros separados |

> El problema surge de una charla en la AOG Neuquén y de notas periodísticas locales. Es una **hipótesis respaldada**, no un dato medido por nosotros.

## 2. La solución

Un ciclo de tres pasos que conecta a la unidad con la ruta:

```
  ANTES DE SALIR (L05)          ANTES DE ENTRAR (L18)          EN RUTA / AL TERMINAR
 ┌─────────────────────┐      ┌──────────────────────┐      ┌──────────────────────┐
 │ Checklist del chofer│ ───► │ Estado del tramo de  │ ───► │ El chofer reporta lo │
 │ Si falta algo o un  │      │ acceso, reportes,    │      │ que vio: corte, bache│
 │ documento vence, el │      │ noticias y antigüedad│      │ daño, "sin novedad"  │
 │ viaje queda en      │      │ de cada dato. Ruta   │      │                      │
 │ alerta              │      │ recomendada          │      │                      │
 └─────────────────────┘      └──────────────────────┘      └──────────┬───────────┘
            ▲                                                          │
            └──────────── actualiza la ficha de la unidad y el mapa ◄──┘
```

**Regla de alcance:** si una función no ayuda a verificar un tramo antes de entrar o a decidir qué unidad revisar, queda afuera.

## 3. Funcionalidades

### L18 — Estado de tramos

- Mapa con los tramos de acceso pintados por color: **rojo**, **amarillo**, **verde** y **gris "sin verificar"**.
- Panel del tramo: estado, reportes activos, fotos, noticias con link y **la fecha de cada dato**.
- Sección **Antecedentes**: riesgo histórico del tramo a partir de noticias reales (por ejemplo, "4 cortes por protesta en los últimos 12 meses").
- **Reporte del chofer tipo Waze** en un solo formulario: tipo (lista cerrada), tramo, km, foto y comentario opcionales.
- Confirmación entre choferes: un reporte solo pinta amarillo; dos choferes distintos lo pasan a rojo.
- **Rutas alternativas:** 2 destinos con 2 rutas precalculadas cada uno. Se recomienda la de menor tiempo penalizado, respetando un "tiempo extra aceptable".
- **Modo sin señal:** copia local, etiqueta "dato de hace X h", cola de reportes y comparación de versiones al volver la señal ("qué cambió").

### L05 — Qué unidad revisar

- **Ficha única por unidad** que junta los tres orígenes: checklist pre-viaje, reporte del chofer y entrada de taller.
- **Checklist pre-viaje:** rueda de auxilio, gato, llave de ruedas, botiquín, matafuego, documentación y repuestos básicos.
- **Detección de fallas repetidas** entre registros escritos de forma distinta, gracias a la clasificación con IA.
- **Puntaje de revisión transparente** (reglas, no predicción) y **lista ordenada de unidades con el motivo al lado**, por ejemplo: *"Frenos: 3 registros en 6 meses (checklist, chofer y taller)"*.
- Bloqueo de salida si hay un **documento vencido** (L10).

## 4. Cómo usamos la IA

La IA hace trabajo real: transforma datos desordenados en datos que el sistema usa para decidir. Siempre con validación y con un plan B sin IA.

| Uso | Módulo | Entrada | Salida | Prioridad |
|---|---|---|---|---|
| **IA-1 Extractor de noticias** | `servidor/extraer.py` | Texto, URL y fecha de la noticia | Eventos en JSON: tramo, km, tipo, fecha y cita textual | Núcleo |
| **IA-2 Clasificador de registros** | `nucleo/` (L05) | Texto libre del taller, chofer o checklist | Componente de la lista cerrada, falla o mantenimiento, resumen | Núcleo |
| **IA-3 Reporte en lenguaje natural** | `dispositivo/` | *"Piquete en la 7 a la altura del km 40, no se pasa"* | Formulario precargado que el chofer confirma | Extra |
| **IA-4 Briefing antes del ingreso** | `dispositivo/` | Estado del tramo, la ruta y los eventos | 3 líneas para el chofer citando los ids de eventos | Extra |

**Por qué IA-2 es clave:** el taller escribe *"cambio pastillas tren delantero"*, el chofer *"frena largo"* y el checklist *"ruido al frenar"*. Sin clasificación, esos tres registros nunca coinciden y la falla repetida queda escondida.

### Reglas para que la IA no invente

1. **Salida estructurada** validada con Pydantic. Si no valida, se reintenta una vez y luego se descarta.
2. **Listas cerradas:** el tramo debe existir en el catálogo y el tipo o componente debe estar en su lista. Si no, va a revisión manual.
3. **La URL nunca la escribe la IA:** se copia de la entrada. La IA devuelve una **cita textual** y el sistema verifica que aparezca en el artículo original.
4. **Temperatura 0** y prompts versionados en `servidor/prompts/`.
5. **Caché por hash de la entrada:** una noticia ya procesada no vuelve a llamar a la API. La demo corre sin internet.
6. **Validación humana:** ningún evento entra a `estado.json` sin aprobación en la página "Validar eventos".
7. **Plan B sin IA:** reglas por palabras clave en `nucleo/fallback.py` y un `ultimo.json` pre-generado en el repo.
8. **Un solo punto de entrada:** `llm.completar_json(prompt, esquema)`. Cambiar de proveedor toca un solo archivo.

## 5. Arquitectura

El código separa a propósito lo que corre en el **servidor** de lo que corre en el **dispositivo** del chofer.

```
SERVIDOR  (en la hackathon: script que se corre a mano; en producción, cada hora)
──────────────────────────────────────────────────────────────────────────────
 datos/noticias.csv ──► IA-1 extractor ──► Validar eventos (humano) ──► publicar
                                                                          │
                                         estado_<fecha-hora>.json  +  ultimo.json

DISPOSITIVO  (app del chofer / jefe de logística — Streamlit)
──────────────────────────────────────────────────────────────────────────────
 Con señal:   descarga ultimo.json, guarda copia local, sube la cola de reportes
 Sin señal:   usa la copia local, muestra "dato de hace X h",
              si supera el umbral el tramo pasa a gris "sin verificar"
 Al volver:   compara la copia local con el nuevo ultimo.json
              → eventos nuevos, eventos cerrados y tramos que cambiaron de color

NÚCLEO  (lógica pura, sin pantalla, con tests)
──────────────────────────────────────────────────────────────────────────────
 reglas_l18 · rutas · reglas_l05 · llm · fallback · reloj · config · db
```

- **Estado compartido en SQLite:** dos pestañas del navegador pueden ser dos choferes distintos y ver los mismos reportes. Cada pestaña elige su identidad con un selector ("Soy: chofer Ana / chofer Beto / jefe de logística").
- **Reloj de demo:** toda la lógica usa `reloj.ahora()` y nunca `datetime.now()`. Un botón permite simular el paso del tiempo para mostrar vencimientos y el gris.
- **Mapa sin tiles:** `folium.Map(tiles=None)` con líneas GeoJSON. Los tiles de OpenStreetMap son opcionales y se activan con un switch si hay internet.

## 6. Estructura del repositorio

```
ruta-lista/
├── README.md
├── requirements.txt
├── .env.example                ← variables de entorno de ejemplo (sin claves reales)
├── docs/
│   ├── arquitectura.md
│   ├── decisiones-tecnicas.md  ← decisiones H1 a H19
│   ├── plan-ia.md              ← prompts, métricas y resultados de evaluación
│   ├── producto.md             ← problema, usuarios, caso de uso, fuentes y dudas
│   ├── limitaciones.md
│   ├── respuestas-organizacion.md
│   └── cambios.md
├── datos/
│   ├── tramos.geojson          ← 5-6 tramos de acceso
│   ├── rutas.json              ← 2 destinos × 2 rutas (lista de tramos + tiempo base)
│   ├── noticias.csv            ← corpus verificado de noticias
│   ├── unidades.csv            ← 4 unidades de demo
│   ├── registros_checklist.csv ← registros "dispersos" a propósito
│   ├── registros_chofer.csv
│   ├── registros_taller.csv
│   ├── referencia/             ← set etiquetado a mano para evaluar la IA
│   └── fotos/
├── nucleo/
│   ├── modelos.py              ← Pydantic: Tramo, Evento, Reporte, Unidad, Registro
│   ├── db.py                   ← acceso a SQLite
│   ├── config.py               ← umbrales, vigencias y pesos
│   ├── reloj.py                ← reloj de demo
│   ├── reglas_l18.py           ← color, coincidencia, vencimiento y cierre
│   ├── rutas.py                ← recomendación con penalización
│   ├── reglas_l05.py           ← puntaje, bandas y motivos
│   ├── llm.py                  ← cliente único de IA + caché
│   └── fallback.py             ← reglas sin IA
├── servidor/
│   ├── prompts/                ← prompts versionados
│   ├── extraer.py              ← IA-1
│   ├── validar.py              ← página "Validar eventos"
│   ├── publicar.py             ← genera estado_<fecha>.json y ultimo.json
│   └── salida/                 ← incluye un ultimo.json pre-generado (plan B)
├── dispositivo/
│   ├── app.py                  ← Streamlit: mapa, reporte, rutas y L05
│   ├── sync.py                 ← copia local, cola y comparación de versiones
│   └── cache/
└── tests/
```

## 7. Instalación

**Requisitos:** Python 3.11 o superior y Git.

```bash
git clone https://github.com/<org>/ruta-lista.git
cd ruta-lista

python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

Dependencias principales (`requirements.txt`):

```
streamlit>=1.40
folium>=0.17
streamlit-folium>=0.22
pydantic>=2.7
python-dotenv>=1.0
pytest>=8.0
```

La IA se llama por HTTP con la librería estándar (`nucleo/llm.py`), así que no hace falta instalar el SDK de ningún proveedor.

### Variables de entorno

Copiar `.env.example` a `.env` y completar. **Nunca subir `.env` al repo** (ya está en `.gitignore`).

```bash
cp .env.example .env
```

| Variable | Descripción | Ejemplo |
|---|---|---|
| `LLM_PROVEEDOR` | `gemini`, `groq` o `ninguno` (usa solo el plan B) | `gemini` |
| `LLM_API_KEY` | Clave de la API del proveedor elegido | — |
| `LLM_MODELO` | Modelo a usar | según el proveedor |
| `RUTA_DB` | Ruta del archivo SQLite | `datos/ruta_lista.db` |
| `MODO_DEMO` | Habilita el reloj de demo y los botones de simulación | `true` |

Sin clave de API la app funciona igual: usa la caché, el `ultimo.json` pre-generado y las reglas de `fallback.py`.

## 8. Cómo correrlo

### 8.1 Inicializar la base de datos con los datos de demo

```bash
python -m nucleo.db --semillas
```

Crea las tablas de `nucleo/schema.sql` y carga la demo de `nucleo/semillas.sql`. Si la base ya existe, no la toca. La app también la crea sola al arrancar.

### 8.2 Lado servidor (opcional, por consola)

```bash
# 1. Extraer eventos de datos/noticias.csv con la IA (o con el plan B si no hay clave)
python -m servidor.extraer

# 2. Publicar el estado de los tramos
python -m servidor.publicar
# → servidor/salida/estado_v<N>.json y servidor/salida/ultimo.json
```

La validación humana de las noticias se hace en la pantalla **Validar noticias** de la app. También se puede extraer y publicar desde ahí con un botón.

### 8.3 La app (chofer + base)

```bash
streamlit run app/inicio.py
```

Abrir `http://localhost:8501`. La barra lateral tiene las 5 pantallas y el panel **Control de demo**.

### 8.4 Atajos de demo

| Acción | Dónde |
|---|---|
| Simular "sin señal" | Switch "Dispositivo con señal" en la barra lateral |
| Simular el paso del tiempo | Botones "+1 h" y "+12 h" (solo con `MODO_DEMO=true`) |
| Reiniciar la demo | Botón "Reiniciar datos de demo" o `python -m nucleo.db --reiniciar` |
| Correr los tests | `pytest` |

## 9. Reglas del negocio

Todos los valores son **supuestos declarados**, viven en `nucleo/config.py` y se validan con los mentores.

### 9.1 Color del tramo (L18)

Orden de evaluación: **rojo > amarillo > gris > verde**. El riesgo nunca se esconde: un tramo rojo con dato viejo se muestra rojo con la etiqueta "dato de hace X h".

| Color | Condición |
|---|---|
| Rojo | Evento confirmado vigente: 2 o más choferes distintos reportan lo mismo, o una fuente validada lo respalda |
| Amarillo | Al menos un reporte pendiente de un solo chofer, o un evento con un solo "Liberado" ("posiblemente liberado") |
| Gris "sin verificar" | La última verificación del tramo supera las 12 h |
| Verde | Sin eventos vigentes y verificado en las últimas 12 h (un reporte "Sin novedad" cuenta como verificación) |

**Mismo evento:** mismo tramo, mismo tipo, el primero sigue vigente, choferes distintos y, si ambos cargaron km, una diferencia de 2 km o menos. El mismo chofer no puede confirmar su propio reporte.

**Cierre de un evento:** 2 choferes distintos reportan "Sin novedad" o "Liberado" después del evento, o se cumple su vigencia.

### 9.2 Vigencias y penalizaciones por tipo

| Tipo | Vigencia pendiente | Vigencia confirmado | Penalización en ruta |
|---|---|---|---|
| Corte | 24 h | 24 h (se renueva con cada confirmación) | Ruta bloqueada |
| Protesta | 24 h | 24 h | Ruta bloqueada |
| Viento / lluvia / nieve | 12 h | 12 h | +30 min |
| Tramo en mal estado / bache | 24 h | 30 días o hasta un reporte de reparación | +20 min |
| Daño en la unidad | No afecta al tramo, va a L05 | — | — |
| Sin novedad / liberado | No crea evento, renueva la verificación | — | — |

- Tramo amarillo: +10 min por incertidumbre.
- **Tiempo extra aceptable:** 45 min, editable en pantalla.

### 9.3 Uso de las noticias

- **Antecedentes (riesgo histórico):** cortes, protestas y clima. Se muestran con su fecha real y **no** pintan el color de hoy.
- **Estado estructural:** baches, ripio deteriorado y obras. Vigentes 30 días o hasta una noticia o reporte de reparación. **Sí** pueden pintar el tramo.

### 9.4 Puntaje de revisión de unidades (L05)

| Regla | Puntos |
|---|---|
| Falla repetida: mismo componente con 2 o más registros en 180 días | +40, más 10 por registro extra (tope 60) |
| Daño abierto | +30 por componente |
| Faltante en el último checklist | +20 (+25 si es matafuego o botiquín) |
| Documento que vence en 30 días o menos | +15 |
| Documento vencido | +40 y **la unidad no puede salir** |
| Km desde el último servicio mayor a 15.000 | +10 (+20 si supera 20.000) |

| Banda | Puntaje | Acción |
|---|---|---|
| Alta | 60 o más | Revisar antes del próximo viaje |
| Media | 30 a 59 | Revisar en el próximo servicio |
| Baja | Menos de 30 | Sin acción |

**Componentes (lista cerrada):** frenos · neumáticos · luces · hidráulica · carrocería · motor · equipamiento de seguridad · documentación.

## 10. Modelo de datos

El contrato se congela antes de programar. Cambiarlo requiere avisar al integrador técnico.

```json
// tramo
{ "id": "tramo-acceso-A", "nombre": "Acceso Locación A", "ruta": "RP7",
  "km_inicio": 38, "km_fin": 45, "superficie": "ripio",
  "geometria": { "type": "LineString", "coordinates": [[-68.9, -38.4], [-68.8, -38.3]] } }

// evento (noticia validada o reporte de chofer)
{ "id": "ev-001", "tramo": "tramo-acceso-A", "km": 42,
  "tipo": "bache",
  "origen": "noticia",              // noticia | chofer
  "estado": "confirmado",           // pendiente | confirmado | vencido | cerrado
  "confirmaciones": 2,
  "choferes": ["ana", "beto"],
  "fecha_evento": "2026-12-05T08:00",
  "vence": "2026-12-06T08:00",
  "url_fuente": "https://...",      // obligatorio si origen = noticia
  "cita": "texto literal del artículo",
  "foto": null, "validado": true }

// estado.json (lo que publica el servidor)
{ "version": 14, "generado": "2026-12-09T09:00", "eventos": [] }

// unidad
{ "id": "U-12", "patente": "AB123CD", "km_actual": 182000,
  "km_ultimo_servicio": 165000,
  "documentos": [{ "tipo": "VTV", "vence": "2026-12-20" }] }

// registro (historial de la unidad)
{ "id": "r-001", "unidad": "U-12",
  "origen": "taller",               // checklist | chofer | taller
  "texto_original": "cambio pastillas tren delantero",
  "componente": "frenos",           // asignado por IA-2 o fallback
  "clasificado_por": "ia",          // ia | fallback | manual
  "fecha": "2026-10-02", "foto": null, "estado": "abierto" }
```

`version` permite detectar cambios entre publicaciones y `id` permite saber qué evento es nuevo o desapareció.

## 11. Configuración

Todos los umbrales están en `nucleo/config.py` para poder cambiarlos en segundos:

```python
UMBRAL_SIN_VERIFICAR_H = 12
TOLERANCIA_KM_MISMO_EVENTO = 2
CONFIRMACIONES_PARA_ROJO = 2
LIBERACIONES_PARA_CERRAR = 2
PENALIZACION_AMARILLO_MIN = 10
TIEMPO_EXTRA_ACEPTABLE_MIN = 45

VENTANA_FALLA_REPETIDA_DIAS = 180
VENTANA_VENCIMIENTO_DOC_DIAS = 30
KM_SERVICIO_UMBRAL_1 = 15_000
KM_SERVICIO_UMBRAL_2 = 20_000
```

## 12. Tests y evaluación de la IA

```bash
pytest -q
```

Los tests cubren las reglas puras del núcleo: color del tramo, coincidencia de reportes, vencimientos, cierre de eventos, recomendación de rutas, puntaje de L05 y comparación de versiones.

### Evaluación de la IA

```bash
python -m servidor.evaluar
```

Compara la salida de IA-1 e IA-2 contra el set etiquetado a mano en `datos/referencia/` y anota los resultados en `docs/plan-ia.md`.

| Uso | Set de referencia | Meta |
|---|---|---|
| IA-1 Extractor de noticias | 10 noticias | 8 de 10 con tramo y tipo correctos |
| IA-2 Clasificador de registros | 15 registros | 13 de 15 con el componente correcto |

## 13. Guion de demo

Duración: 3 minutos.

1. **Mapa:** un tramo verde y otro rojo. Click en el rojo → tipo, foto, fuente con link y fecha.
2. **Dos choferes en vivo:** el chofer 1 reporta un corte → el tramo pasa a amarillo. El chofer 2 confirma → rojo, y **la ruta recomendada cambia**.
3. **Sin señal:** se activa el switch → "dato de hace X h". Vuelve la señal → panel "qué cambió".
4. **Checklist:** un camión sin gato → alerta en el viaje.
5. **Antes y después en L05:** tres registros sueltos escritos distinto → la IA los clasifica → ficha única con *"Frenos: 3 registros en 6 meses"*.
6. **Lista de unidades a revisar** ordenada por puntaje, con el motivo al lado.

Hay un **video de respaldo** grabado por si falla el equipo o la conexión.

## 14. Limitaciones y honestidad de los datos

- Los **datos de rutas son de demostración**, curados a partir de noticias reales con su link y su fecha original. No existe una fuente abierta con el estado de los accesos.
- Los **reportes de choferes** y el **"tiempo real"** se simulan en la demo.
- El **modo sin señal** es una simulación: en Streamlit todo corre en el servidor. En una app real, la copia local y la cola vivirían en el celular.
- La **geometría de los tramos** es aproximada y se dibujó con OpenStreetMap solo como referencia.
- Los **umbrales y pesos** son supuestos declarados, no valores calibrados con datos de la industria.
- **No hay login ni roles reales:** la identidad se elige con un selector.
- La IA puede equivocarse: por eso hay listas cerradas, verificación de citas, validación humana y un plan B sin IA.

## 15. Próximos pasos

Fuera del alcance de la hackathon, pero en el camino del producto:

- App móvil con almacenamiento local real y sincronización en segundo plano.
- Búsqueda automática de fuentes cada hora.
- Integración con GPS y telemetría de las unidades.
- Login, roles y aprobación de reportes por el jefe de logística.
- Notificaciones push cuando cambia un tramo de la ruta asignada.
- Routing completo y offline de la región.
- Integración con el sistema de taller y el stock de repuestos.
- Calibración de umbrales y pesos con datos históricos de las operadoras.

## 16. Cómo trabajamos (contribución)

- **Cada integrante es dueño de una carpeta.** Si necesitás tocar algo de otro módulo, avisá primero.
- **Ramas:** `modulo/descripcion-corta` (por ejemplo, `l18/regla-color`). Nada se sube directo a `main`.
- **Commits chicos** y descriptivos, en español: `l18: agrega vencimiento por tipo`.
- **Merges a `main`** los hace el integrador técnico cada 30 minutos durante la hackathon.
- **El modelo de datos no se cambia** sin avisar al integrador.
- **Nada de claves en el código.** Todo va en `.env`.
- **Tareas:** se gestionan en GitHub Projects. Etiquetas usadas:

| Etiqueta | Significado |
|---|---|
| `pre-hackathon` | Trabajo del lunes y el martes |
| `dia-hackathon` | Trabajo del miércoles |
| `L18` / `L05` / `IA` / `datos` / `pantalla` / `pitch` | Área |
| `nucleo` | Imprescindible para la demo |
| `extra` | Solo si sobra tiempo |
| `ayuda-rapida` | Tarjetas de 20 a 40 min para los ayudantes |
| `requiere-ok-codigo-previo` | Código preparado antes del evento, sujeto a lo que permita la organización |
| `bug` | Error encontrado en QA |

## 17. Equipo

| Integrante | Rol | Módulo |
|---|---|---|
| Juan Alvarez | Coordinación, producto y pitch | `docs/`, tablero |
| Pablo Ruiz Diaz | Modelo de datos e integrador técnico | `nucleo/modelos.py`, `nucleo/db.py`, `dispositivo/sync.py` |
| Kevin Ouviña | Reglas de L18 y rutas | `nucleo/reglas_l18.py`, `nucleo/rutas.py` |
| Bryan Hernandez | IA | `nucleo/llm.py`, `servidor/` |
| Julieta Fernandez | Datos reales y validación | `datos/`, `servidor/validar.py` |
| Fausto Kegel | Pantallas | `dispositivo/app.py` |
| Santino Resch | L05 completo | `nucleo/reglas_l05.py`, pantalla de L05 |

Con el apoyo de los ayudantes y mentores de la hackathon.

## 18. Fuentes y licencias

- **Noticias:** medios locales (Diario Río Negro, LM Neuquén) y comunicados de Vialidad. Cada evento conserva su link y su fecha original en `datos/noticias.csv`. Los textos pertenecen a sus autores y se usan solo como referencia.
- **Geometría de referencia:** © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), bajo licencia ODbL. Respetamos su política de uso de tiles: la demo no depende de ellos.
- **Clima (opcional):** [Open-Meteo](https://open-meteo.com/), uso libre no comercial.
- **Fotos:** propias o con licencia libre, con su origen indicado en `datos/fotos/FUENTES.md`.
- **Código:** licencia MIT (a confirmar con la organización de la hackathon).

---

*Hecho en Neuquén para la Hackathon IA en Oil & Gas 2026.*
