"""Plan B sin IA: reglas por palabras clave.

Se usa cuando no hay clave de API, no hay internet o la IA devuelve algo inválido.
Es peor que la IA (no entiende sinónimos raros), pero nunca inventa: si no encuentra
nada devuelve None y el dato va a revisión manual.
"""
import re
import unicodedata

from .modelos import Clasificacion, EventoExtraido, ReporteNatural


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return sin_tildes.lower()


# El orden importa: "rueda de auxilio" es equipamiento antes que neumáticos,
# "aceite hidráulico" es hidráulica antes que motor.
PALABRAS_COMPONENTE = [
    ("equipamiento_seguridad", ["matafuego", "extintor", "botiquin", "gato", "llave de rueda", "auxilio", "baliza triangul"]),
    ("documentacion", ["rto", "vtv", "seguro", "cedula", "habilitacion", "documenta"]),
    ("frenos", ["pastilla", "freno", "frena", "disco", "cinta"]),
    ("hidraulica", ["hidraul", "manguera", "bomba", "grua"]),
    ("motor", ["temperatura", "aceite", "correa", "no arranca", "humo", "motor", "recalient", "inyector"]),
    ("neumaticos", ["cubierta", "goma", "pinch", "rueda", "presion", "neumatic"]),
    ("luces", ["faro", "luz", "luces", "giro", "lampara", "optica"]),
    ("carroceria", ["abolla", "puerta", "parabrisas", "espejo", "chapa", "carroc", "paragolpe"]),
]

PALABRAS_MANTENIMIENTO = ["sin falla", "service", "preventiv", "programad", "rutina", "control periodico"]

PALABRAS_TIPO = [
    ("protesta", ["protesta", "piquete", "manifestant", "trabajadores", "gremi", "reclamo", "bloqueo"]),
    ("corte", ["corte", "cortaron", "corto", "cortada", "interrump", "no se pasa", "cerrad"]),
    ("nieve", ["nieve", "nevad", "hielo", "escarcha"]),
    ("lluvia", ["lluvia", "anegad", "barro", "precipitac", "inundad"]),
    ("viento", ["viento", "rafaga"]),
    ("mal_estado", ["bache", "pozo", "deformac", "deterior", "mal estado", "calzada rota", "socavon"]),
]

PALABRAS_REPORTE_EXTRA = [
    ("sin_novedad", ["sin novedad", "todo ok", "todo bien", "tranquilo", "se pasa bien"]),
    ("liberado", ["liberad", "ya se pasa", "reabri", "reparad", "levantaron"]),
    ("dano_unidad", ["se rompio", "pinche", "perdida de", "rotura", "falla del camion", "falla de la unidad"]),
]

RE_RUTA = re.compile(r"\b(rp|rn|ruta provincial|ruta nacional|ruta|la)\s*(?:n[o°º]?\.?\s*)?(\d{1,3})\b")
RE_KM = re.compile(r"(?:\bkm|kilometro)\s*(\d+(?:[.,]\d+)?)")


def clasificar_registro(texto: str) -> Clasificacion:
    t = normalizar(texto)
    componente = next((c for c, palabras in PALABRAS_COMPONENTE if any(p in t for p in palabras)), None)
    naturaleza = "mantenimiento" if any(p in t for p in PALABRAS_MANTENIMIENTO) else "falla"
    resumen = (texto or "").strip()[:200] or "Sin descripción"
    return Clasificacion(componente=componente, naturaleza=naturaleza, resumen=resumen)


def detectar_tipo(texto: str, incluir_reporte: bool = False) -> str | None:
    t = normalizar(texto)
    grupos = (PALABRAS_REPORTE_EXTRA if incluir_reporte else []) + PALABRAS_TIPO
    return next((tipo for tipo, palabras in grupos if any(p in t for p in palabras)), None)


def detectar_km(texto: str) -> float | None:
    m = RE_KM.search(normalizar(texto))
    return float(m.group(1).replace(",", ".")) if m else None


def detectar_ruta(texto: str) -> str | None:
    m = RE_RUTA.search(normalizar(texto))
    if not m:
        return None
    prefijo = "RN" if m.group(1) in ("rn", "ruta nacional") else "RP"
    return f"{prefijo}{m.group(2)}"


def ubicar_tramo(tramos: list[dict], ruta_vial: str | None, km: float | None) -> int | None:
    """Devuelve el tramo cuyo ruta_vial coincide y que contiene el km. Si hay duda, None."""
    if not ruta_vial:
        return None
    candidatos = [t for t in tramos if (t.get("ruta_vial") or "").upper() == ruta_vial.upper()]
    if km is not None:
        en_rango = [t for t in candidatos
                    if t.get("km_inicio") is not None and t["km_inicio"] <= km <= t["km_fin"]]
        if len(en_rango) == 1:
            return en_rango[0]["id_tramo"]
    if len(candidatos) == 1:
        return candidatos[0]["id_tramo"]
    return None


def oraciones(texto: str) -> list[str]:
    """Parte el texto en oraciones sin modificar ninguna letra (cada una es subcadena literal)."""
    return [o.strip().rstrip(".") for o in re.split(r"(?<=[.!?])\s+", texto or "") if o.strip()]


def extraer_noticia(texto: str, tramos: list[dict]) -> list[EventoExtraido]:
    eventos = []
    for oracion in oraciones(texto):
        tipo = detectar_tipo(oracion)
        if not tipo:
            continue
        km = detectar_km(oracion) if detectar_km(oracion) is not None else detectar_km(texto)
        ruta = detectar_ruta(oracion) or detectar_ruta(texto)
        tramo = ubicar_tramo(tramos, ruta, km)
        if len(oracion) >= 5:
            eventos.append(EventoExtraido(tramo_id=tramo, km=km, tipo=tipo, cita_textual=oracion))
        break  # una noticia = un evento en el plan B, para no duplicar
    return eventos


def interpretar_reporte(frase: str, tramos: list[dict]) -> ReporteNatural:
    tipo = detectar_tipo(frase, incluir_reporte=True)
    km = detectar_km(frase)
    tramo = ubicar_tramo(tramos, detectar_ruta(frase), km)
    return ReporteNatural(tramo_id=tramo, tipo=tipo, km=km, comentario=frase.strip()[:2000] or None)
