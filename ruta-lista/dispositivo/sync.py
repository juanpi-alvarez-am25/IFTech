"""Funcionamiento sin señal (H7, H9, H13).

- Con señal el dispositivo descarga servidor/salida/ultimo.json y lo guarda como copia local.
- Sin señal muestra la copia local con su antigüedad. Un tramo VERDE cuya última
  verificación supera el umbral pasa a GRIS; ROJO y AMARILLO se mantienen (el riesgo nunca se esconde).
- Lo que el chofer carga sin señal va a la cola_local y se envía al reconectar.
- Al reconectar se compara la versión local con la nueva: "qué cambió mientras no tenías señal".
"""
import json
import shutil
from pathlib import Path

from nucleo import config, reglas_l05, reglas_l18, reloj

def archivo_servidor() -> Path:
    return Path(config.DIR_SALIDA) / "ultimo.json"


def archivo_local() -> Path:
    return Path(config.DIR_CACHE_DISPOSITIVO) / "ultimo_local.json"


def _leer(ruta: Path) -> dict | None:
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def leer_servidor() -> dict | None:
    return _leer(archivo_servidor())


def leer_local() -> dict | None:
    return _leer(archivo_local())


def descargar() -> dict | None:
    origen, destino = archivo_servidor(), archivo_local()
    if not origen.exists():
        return None
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(origen, destino)
    return leer_local()


def aplicar_antiguedad(estado: dict, ahora, umbral_horas: float) -> dict:
    """Copia del estado con los colores que corresponden a la hora del dispositivo."""
    copia = json.loads(json.dumps(estado))
    for t in copia["tramos"]:
        horas = reloj.horas_entre(t.get("ultima_verificacion"), ahora)
        t["horas_desde_ultima"] = horas
        if t["color"] == "verde" and (horas is None or horas > umbral_horas):
            t["color"] = "gris"
    return copia


def comparar(viejo: dict | None, nuevo: dict | None) -> dict:
    if not viejo or not nuevo:
        return {"desde": None, "hasta": None, "nuevos": [], "cerrados": [], "cambios_color": []}
    ev_v = {e["ref"]: e for e in viejo["eventos"]}
    ev_n = {e["ref"]: e for e in nuevo["eventos"]}
    nombres = {t["id_tramo"]: t["nombre"] for t in nuevo["tramos"]}
    color_v = {t["id_tramo"]: t["color"] for t in viejo["tramos"]}
    return {
        "desde": viejo.get("version"), "hasta": nuevo.get("version"),
        "nuevos": [{**e, "tramo": nombres.get(e["tramo_id"])} for r, e in ev_n.items() if r not in ev_v],
        "cerrados": [{**e, "tramo": nombres.get(e["tramo_id"])} for r, e in ev_v.items() if r not in ev_n],
        "cambios_color": [{"tramo": t["nombre"], "antes": color_v.get(t["id_tramo"]), "despues": t["color"]}
                          for t in nuevo["tramos"] if color_v.get(t["id_tramo"]) != t["color"]],
    }


# ---------------- Cola local ----------------

def encolar(con, operacion: str, payload: dict) -> int:
    cur = con.execute("INSERT INTO cola_local (operacion, payload, creado_en) VALUES (?, ?, ?)",
                      (operacion, json.dumps(payload, ensure_ascii=False), reloj.ahora_txt(con)))
    con.commit()
    return cur.lastrowid


def pendientes(con, ids: list[int]) -> list[dict]:
    if not ids:
        return []
    marcas = ",".join("?" * len(ids))
    return [dict(f) for f in con.execute(
        f"SELECT * FROM cola_local WHERE id_cola IN ({marcas}) AND enviado_en IS NULL ORDER BY id_cola", ids)]


def enviar(con, ids: list[int]) -> list[dict]:
    """Envía al servidor lo que se cargó sin señal, en orden. Conserva la fecha original del reporte."""
    resultados = []
    for item in pendientes(con, ids):
        datos = json.loads(item["payload"])
        try:
            if item["operacion"] == "reporte":
                r = reglas_l18.registrar_reporte(con, **datos)
            elif item["operacion"] == "checklist":
                r = reglas_l05.registrar_checklist(con, **datos)
                r = {"mensaje": "Checklist enviado" + (f" (faltan: {', '.join(r['faltantes'])})" if r["faltantes"] else "")}
            else:
                raise ValueError(f"Operación desconocida: {item['operacion']}")
            con.execute("UPDATE cola_local SET enviado_en = ?, error = NULL WHERE id_cola = ?",
                        (reloj.ahora_txt(con), item["id_cola"]))
            resultados.append({"id_cola": item["id_cola"], "ok": True, "mensaje": r["mensaje"]})
        except Exception as e:  # se guarda el error y se sigue con el resto
            con.execute("UPDATE cola_local SET error = ? WHERE id_cola = ?", (str(e), item["id_cola"]))
            resultados.append({"id_cola": item["id_cola"], "ok": False, "mensaje": str(e)})
        con.commit()
    return resultados
