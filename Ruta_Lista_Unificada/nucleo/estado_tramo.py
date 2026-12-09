"""Calculadora pura del color de un tramo (L18).

Es la MISMA función para el servidor y para el dispositivo sin señal: no lee la base
ni el reloj, solo recibe datos. La vista v_tramo_estado de schema.sql aplica la misma
regla en SQL y tests/test_estado_puro.py comprueba que las dos coinciden.

Precedencia: rojo > amarillo > gris > verde.
"""
from . import reloj

PRIORIDAD = ("verde", "gris", "amarillo", "rojo")


def calcular_color(niveles, ultima_verificacion, ahora, umbral_gris_horas: float) -> str:
    """niveles: nivel ('rojo' o 'amarillo') de cada evento activo del tramo.
    ultima_verificacion: fecha del último reporte o confirmación (None si nunca hubo)."""
    niveles = list(niveles)
    if "rojo" in niveles:
        return "rojo"
    if niveles:
        return "amarillo"
    horas = reloj.horas_entre(ultima_verificacion, ahora)
    if horas is None or horas > umbral_gris_horas:
        return "gris"
    return "verde"


def peor(colores) -> str:
    """El color más grave de una lista (para resumir una ruta)."""
    return max(colores, key=PRIORIDAD.index, default="gris")


def estado_local(estado: dict, ahora, umbral_gris_horas: float, propios: list[dict] | None = None) -> dict:
    """Copia del estado publicado con los colores que corresponden a la hora del dispositivo.

    - Los eventos de la copia se conservan aunque haya pasado el tiempo: sin señal el
      riesgo nunca se esconde. Un verde viejo sí pasa a gris.
    - propios: reportes que este dispositivo tiene en cola. Un evento propio pinta el
      tramo de amarillo SOLO en este dispositivo; cualquier reporte propio cuenta como
      verificación reciente del tramo."""
    copia = {**estado, "tramos": [dict(t) for t in estado["tramos"]]}
    propios = propios or []
    for t in copia["tramos"]:
        niveles = [e["nivel"] for e in estado["eventos"] if e["tramo_id"] == t["id_tramo"]]
        mios = [p for p in propios if p["tramo_id"] == t["id_tramo"]]
        niveles += ["amarillo" for p in mios if p.get("crea_evento")]
        fechas = [f for f in [t.get("ultima_verificacion"), *(p["fecha"] for p in mios)] if f]
        ultima = max(fechas, key=reloj.a_fecha) if fechas else None
        t["horas_desde_ultima"] = reloj.horas_entre(ultima, ahora)
        t["ultima_verificacion"] = ultima
        t["color"] = calcular_color(niveles, ultima, ahora, umbral_gris_horas)
        t["en_cola"] = len(mios)
    return copia
