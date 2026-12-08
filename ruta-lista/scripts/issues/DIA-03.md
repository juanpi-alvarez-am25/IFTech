**Área:** IA -- **Responsable:** Bryan Hernandez -- **Apoyo:** Julieta Fernandez (validación), un ayudante de IA -- **Estimación:** 1 h 45 min (9:15 a 11:00) -- **Depende de:** DIA-02, PRE-07 -- **Etiquetas:** `dia-miercoles` `ia` `l18` `nucleo-mvp`

COMO jefe de logística QUIERO que las noticias de la zona se conviertan en eventos del mapa con su fuente PARA tener contexto confiable sin leer 20 notas a mano.

**DESCRIPCIÓN**
Implementar IA-1 de punta a punta: `nucleo/llm.py` (cliente único, caché y validación con Pydantic), `servidor/extraer.py` (procesa `noticias.csv` y guarda candidatos), `servidor/validar.py` (página de Streamlit para aprobar, corregir o descartar, según H13) y `servidor/publicar.py` (genera `estado_<fecha-hora>.json` versionado y `ultimo.json`). Si la API falla, se usa `datos/cache_ia/` y `fallback.py`.

**CRITERIOS DE ACEPTACIÓN**
- `python servidor/extraer.py` procesa las noticias y deja los eventos candidatos con `validado = false`.
- Cada candidato tiene un tramo del catálogo, un tipo de la lista y una `cita_textual` que existe en el texto original. Si no cumple, va a "revisión manual".
- La URL del evento se copia de la noticia y nunca la genera la IA.
- La página "Validar eventos" muestra el texto, la extracción y los botones. Solo lo aprobado pasa a `estado.json`.
- `publicar.py` incrementa `version` y escribe `generado`.
- Con el wifi apagado, todo sigue funcionando desde la caché.

**TAREAS TÉCNICAS**
- [ ] Escribir `llm.completar_json(prompt, esquema)` con temperatura 0, un reintento y caché por hash
- [ ] Escribir `extraer.py` usando `prompts/extractor_v1.md` y el catálogo de tramos
- [ ] Validar la cita textual (que esté contenida en el texto, normalizando espacios)
- [ ] Escribir la página `validar.py` (en conjunto con Julieta, que es quien la usa)
- [ ] Escribir `publicar.py` con la versión y la fecha
- [ ] Hacer la prueba sin internet con la caché
- [ ] Mergear antes de las 11:00
