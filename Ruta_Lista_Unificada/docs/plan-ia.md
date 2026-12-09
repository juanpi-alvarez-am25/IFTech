# Plan de IA

> Responsable: Bryan Hernandez. La IA no es un chat de adorno: cada uso convierte datos desordenados en datos con los que el sistema decide.

## Usos

| Uso | Dónde | Entrada | Salida | Prioridad |
|---|---|---|---|---|
| IA-1 Extractor de noticias | `servidor/extraer.py` | Texto, URL y fecha de la noticia | Eventos JSON: tramo, km, tipo, fecha, cita textual | Núcleo |
| IA-2 Clasificador de registros | `nucleo/` (L05) | Texto libre de taller, chofer o checklist | Componente (lista cerrada), falla o mantenimiento, resumen | Núcleo |
| IA-3 Reporte en lenguaje natural | `dispositivo/` | "Piquete en la 7 km 40, no se pasa" | Formulario precargado que el chofer confirma | Extra condicionado |
| IA-4 Briefing antes del ingreso | `dispositivo/` | Estado del tramo y eventos con id | 3 líneas citando ids de eventos | Extra condicionado |

## Reglas para que no invente

1. Salida validada con Pydantic. Si falla, un reintento y después se descarta.
2. Listas cerradas de tramo, tipo y componente. Fuera de lista va a revisión manual.
3. La URL se copia de la entrada. La cita textual se verifica contra el texto original.
4. Temperatura 0 y prompts versionados en `servidor/prompts/`.
5. Caché por hash de la entrada. La demo corre sin internet.
6. Plan B sin IA en `nucleo/fallback.py` y un `ultimo.json` ya generado.

## Proveedor

TODO (Bryan): completar cuando la organización responda D7.
- Candidatos: API de Gemini (Google AI Studio) o Groq.
- Todo pasa por `llm.completar_json(prompt, esquema)`.

## Evaluación

TODO (Bryan + Julieta): set de referencia en `datos/referencia/`.

| Set | Tamaño | Meta | Resultado | Fecha |
|---|---|---|---|---|
| Noticias (tramo y tipo correctos) | 10 | 8/10 | TODO | TODO |
| Registros (componente correcto) | 15 | 13/15 | TODO | TODO |
