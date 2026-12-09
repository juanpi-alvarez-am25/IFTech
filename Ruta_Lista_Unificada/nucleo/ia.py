"""Los 4 usos de IA del proyecto. Cada función devuelve (resultado, origen) donde
origen es 'ia' o 'fallback', para que la pantalla y la base sepan quién decidió.

Reglas anti-invención (docs/plan-ia.md):
- La IA solo puede devolver valores de las listas cerradas (lo valida Pydantic).
- El tramo tiene que existir en el catálogo; si no, va a revisión manual (tramo_id = None).
- La cita tiene que aparecer literal en la noticia; si no, el evento se descarta.
- La URL y la fecha de la noticia nunca las escribe la IA: se copian de la entrada.
"""
import re
from string import Template

from . import config, fallback, llm
from .modelos import Briefing, Clasificacion, EventoExtraido, ReporteNatural, RespuestaExtractor


def _prompt(nombre: str, **variables) -> str:
    plantilla = (config.DIR_PROMPTS / f"{nombre}.txt").read_text(encoding="utf-8")
    return Template(plantilla).safe_substitute(**variables)


def _catalogo(tramos: list[dict]) -> str:
    return "\n".join(
        f"- id {t['id_tramo']}: {t['nombre']} | ruta_vial {t.get('ruta_vial')} | km {t.get('km_inicio')} a {t.get('km_fin')}"
        for t in tramos
    )


def tramos_catalogo(con) -> list[dict]:
    return [dict(f) for f in con.execute(
        "SELECT id_tramo, nombre, ruta_vial, km_inicio, km_fin FROM tramo ORDER BY id_tramo")]


# ---------------- IA-1: extractor de noticias ----------------

def extraer_noticia(con, texto: str) -> tuple[list[EventoExtraido], str, list[str]]:
    """Devuelve (eventos válidos, origen, motivos de descarte)."""
    tramos = tramos_catalogo(con)
    try:
        r = llm.completar_json(_prompt("extractor_v1", catalogo=_catalogo(tramos), texto=texto), RespuestaExtractor)
        eventos, origen = (r.eventos if r.es_relevante else []), "ia"
    except (llm.LLMNoDisponible, llm.LLMRespuestaInvalida):
        eventos, origen = fallback.extraer_noticia(texto, tramos), "fallback"

    ids = {t["id_tramo"] for t in tramos}
    validos, descartes = [], []
    for ev in eventos:
        if ev.cita_textual not in texto:
            descartes.append(f"Cita inventada (no aparece en la nota): «{ev.cita_textual}»")
            continue
        if ev.tramo_id is not None and ev.tramo_id not in ids:
            ev = ev.model_copy(update={"tramo_id": None})
        validos.append(ev)
    return validos, origen, descartes


# ---------------- IA-2: clasificador de registros ----------------

def clasificar_registro(texto: str) -> tuple[Clasificacion, str]:
    try:
        return llm.completar_json(_prompt("clasificador_v1", texto=texto), Clasificacion), "ia"
    except (llm.LLMNoDisponible, llm.LLMRespuestaInvalida):
        return fallback.clasificar_registro(texto), "fallback"


# ---------------- IA-3: reporte en lenguaje natural ----------------

def interpretar_reporte(con, frase: str) -> tuple[ReporteNatural, str]:
    tramos = tramos_catalogo(con)
    try:
        r = llm.completar_json(_prompt("reporte_natural_v1", catalogo=_catalogo(tramos), frase=frase), ReporteNatural)
        if r.tramo_id is not None and r.tramo_id not in {t["id_tramo"] for t in tramos}:
            r = r.model_copy(update={"tramo_id": None})
        return r, "ia"
    except (llm.LLMNoDisponible, llm.LLMRespuestaInvalida):
        return fallback.interpretar_reporte(frase, tramos), "fallback"


# ---------------- IA-4: briefing antes del ingreso ----------------

RE_REF = re.compile(r"\[([a-z]+-\d+)\]")


def _briefing_reglas(tramo: dict, eventos: list[dict], ruta: dict | None, antiguedad: str) -> list[str]:
    color = tramo["color"].upper()
    if eventos:
        detalle = "; ".join(
            f"{config.ETIQUETA_TIPO[e['tipo']].lower()} [{e['ref']}]" + (f" km {e['km']:g}" if e.get("km") is not None else "")
            for e in eventos)
        l1 = f"{tramo['nombre']}: {color} por {detalle}."
    else:
        l1 = f"{tramo['nombre']}: {color}, sin eventos vigentes."
    l2 = f"Última verificación: {antiguedad}."
    if ruta is None:
        l3 = "No hay ruta habilitada hacia el destino: consultar antes de salir."
    else:
        l3 = f"Ruta recomendada: {ruta['nombre']} ({ruta['tiempo_total_min']} min, +{ruta['extra_min']} min sobre la más rápida)."
    return [l1, l2, l3]


def briefing(tramo: dict, eventos: list[dict], ruta: dict | None, antiguedad: str) -> tuple[list[str], str]:
    refs = {e["ref"] for e in eventos}
    contexto = {
        "tramo": f"{tramo['nombre']} (color {tramo['color']})",
        "antiguedad": antiguedad,
        "eventos": "\n".join(
            f"- [{e['ref']}] {e['tipo']} nivel {e['nivel']} origen {e['origen']} km {e.get('km')}"
            for e in eventos) or "- ninguno",
        "ruta": f"{ruta['nombre']} {ruta['tiempo_total_min']} min (+{ruta['extra_min']})" if ruta else "ninguna habilitada",
    }
    try:
        r = llm.completar_json(_prompt("briefing_v1", **contexto), Briefing)
        citadas = {ref for linea in r.lineas for ref in RE_REF.findall(linea)}
        if citadas <= refs:  # no puede citar eventos que no existen
            return r.lineas, "ia"
    except (llm.LLMNoDisponible, llm.LLMRespuestaInvalida):
        pass
    return _briefing_reglas(tramo, eventos, ruta, antiguedad), "fallback"
