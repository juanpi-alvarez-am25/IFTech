# Arquitectura

> Responsable: Pablo Ruiz Diaz. Se actualiza cuando cambia el contrato de datos .

## Vista general

```
noticias.csv ──► IA-1 extractor ──► Validar eventos (humano) ──► publicar ──► ultimo.json
                 (servidor/)         (servidor/validar.py)                        │
                                                                                  ▼
reportes de choferes ──► SQLite (nucleo/db.py) ◄──── dispositivo/sync.py (copia local + cola)
                               │
              ┌────────────────┼──────────────────┐
              ▼                ▼                  ▼
     reglas_l18.py         rutas.py          reglas_l05.py ◄── IA-2 clasificador
     (color, vigencia)     (ruta penalizada)  (puntaje y motivos)
              └────────────────┴──────────────────┘
                               ▼
                     dispositivo/app.py (Streamlit)
```

## Capas

| Capa | Carpeta | Regla | Dueño |
|---|---|---|---|
| Datos | `datos/` | Solo archivos. Nada de lógica | Julieta |
| Núcleo | `nucleo/` | Lógica pura, sin Streamlit, con tests. Usa `reloj.ahora()`, nunca `datetime.now()` | Pablo (modelos, db), Kevin (L18, rutas), Santino (L05), Bryan (llm, fallback) |
| Servidor | `servidor/` | IA-1, validación humana y publicación de `ultimo.json` | Bryan, Julieta |
| Dispositivo | `dispositivo/` | Pantallas y simulación de sin señal. No calcula reglas: llama al núcleo | Fausto (app), Pablo (sync) |
| Tests | `tests/` | Un test por caso de las tarjetas de reglas | Cada dueño de módulo |

## Estructura del repo

```
ruta-lista/
├── README.md
├── docs/
├── datos/
│   ├── tramos.geojson
│   ├── rutas.json
│   ├── noticias.csv
│   ├── unidades.csv
│   ├── registros_*.csv
│   ├── referencia/
│   └── fotos/
├── nucleo/
│   ├── modelos.py  db.py  config.py  reloj.py
│   ├── reglas_l18.py  rutas.py  reglas_l05.py
│   └── llm.py  fallback.py
├── servidor/
│   ├── prompts/  extraer.py  validar.py  publicar.py
├── dispositivo/
│   ├── app.py  sync.py  cache/
└── tests/
```

