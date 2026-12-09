"""Funcionamiento sin señal (H7, H9, H13).

- Con señal el dispositivo descarga servidor/salida/ultimo.json y lo guarda como copia
  local. Cada usuario tiene su propia copia y su propia cola.
- Sin señal muestra la copia local con su antigüedad, calculada con la misma función
  pura que usa el servidor (nucleo/estado_tramo.py). Un verde viejo pasa a gris; rojo y
  amarillo se mantienen. Un reporte propio en cola pinta el tramo de amarillo solo acá.
- Lo que se carga sin señal va a cola_local con un UUID y la hora original.
- Al reconectar se sube la cola EN ORDEN y recién después se baja la versión nueva.
  Cada carga y su recibo (operacion_sync) se guardan en la misma transacción: si el
  envío se repite, el recibo ya existe y no se duplica nada.
"""
import json
import shutil
import uuid
from pathlib import Path

from nucleo import config, estado_tramo, reglas_l05, reglas_l18, reloj
from nucleo.db import atomico, fila


def archivo_servidor() -> Path:
    return Path(config.DIR_SALIDA) / "ultimo.json"


def archivo_local(usuario_id: int | None = None) -> Path:
    nombre = f"usuario_{int(usuario_id)}.json" if usuario_id is not None else "ultimo_local.json"
    return Path(config.DIR_CACHE_DISPOSITIVO) / nombre


def _leer(ruta: Path) -> dict | None:
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def leer_servidor() -> dict | None:
    return _leer(archivo_servidor())


def leer_local(usuario_id: int | None = None) -> dict | None:
    return _leer(archivo_local(usuario_id))


def descargar(usuario_id: int | None = None) -> dict | None:
    origen, destino = archivo_servidor(), archivo_local(usuario_id)
    if not origen.exists():
        return None
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".tmp")
    shutil.copyfile(origen, temporal)   # se copia aparte y se reemplaza de una: nunca queda a medias
    temporal.replace(destino)
    return leer_local(usuario_id)


def propios_en_cola(cola: list[dict]) -> list[dict]:
    """Reportes de camino que el dispositivo todavía no pudo enviar, para pintarlos localmente."""
    salida = []
    for item in cola:
        if item["operacion"] != "reporte":
            continue
        datos = json.loads(item["payload"])
        if datos.get("tipo") == "dano_unidad":
            continue
        salida.append({"tramo_id": datos["tramo_id"], "tipo": datos["tipo"],
                       "fecha": datos.get("fecha") or item["creado_en"],
                       "crea_evento": datos["tipo"] in config.TIPOS_EVENTO})
    return salida


def aplicar_antiguedad(estado: dict, ahora, umbral_horas: float, cola: list[dict] | None = None) -> dict:
    """Copia del estado con los colores que corresponden a la hora del dispositivo."""
    return estado_tramo.estado_local(estado, ahora, umbral_horas, propios_en_cola(cola or []))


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

def encolar(con, operacion: str, payload: dict, usuario_id: int | None = None) -> int:
    cur = con.execute("INSERT INTO cola_local (operacion, payload, creado_en, uuid, usuario_id) VALUES (?, ?, ?, ?, ?)",
                      (operacion, json.dumps(payload, ensure_ascii=False), reloj.ahora_txt(con), str(uuid.uuid4()), usuario_id))
    con.commit()
    return cur.lastrowid


def pendientes(con, usuario_id: int | None = None, solo_sin_error: bool = False) -> list[dict]:
    filtro = " AND error IS NULL" if solo_sin_error else ""
    return [dict(f) for f in con.execute(
        f"SELECT * FROM cola_local WHERE usuario_id IS ? AND enviado_en IS NULL{filtro} ORDER BY id_cola", (usuario_id,))]


def descartar(con, id_cola: int, usuario_id: int | None = None) -> None:
    """Saca de la cola una carga que el servidor rechazó. Solo la puede descartar su dueño."""
    con.execute("DELETE FROM cola_local WHERE id_cola = ? AND usuario_id IS ? AND enviado_en IS NULL", (id_cola, usuario_id))
    con.commit()


def _aplicar(con, operacion: str, datos: dict) -> str:
    if operacion == "reporte":
        return reglas_l18.registrar_reporte(con, **datos, confirmar=False)["mensaje"]
    if operacion == "checklist":
        r = reglas_l05.registrar_checklist(con, **datos, confirmar=False)
        return "Checklist enviado" + (f" (no pasaron: {', '.join(r['faltantes'])})" if r["faltantes"] else "")
    raise ValueError(f"Operación desconocida: {operacion}")


def recibir(con, id_carga: str, operacion: str, datos: dict, usuario_id: int | None = None) -> dict:
    """Lado servidor: aplica una carga una sola vez. La escritura de negocio y su recibo
    entran en la misma transacción; si el recibo ya existe devuelve el resultado guardado."""
    recibo = fila(con, "SELECT resultado FROM operacion_sync WHERE uuid = ?", (id_carga,))
    if recibo:
        return {"mensaje": json.loads(recibo["resultado"])["mensaje"], "repetido": True}
    with atomico(con, "recibir_carga"):
        mensaje = _aplicar(con, operacion, datos)
        con.execute("INSERT INTO operacion_sync (uuid, operacion, usuario_id, resultado, recibido_en) VALUES (?, ?, ?, ?, ?)",
                    (id_carga, operacion, usuario_id, json.dumps({"mensaje": mensaje}, ensure_ascii=False), reloj.ahora_txt(con)))
    return {"mensaje": mensaje, "repetido": False}


def enviar(con, usuario_id: int | None = None, reintentar_errores: bool = True) -> list[dict]:
    """Envía al servidor lo que se cargó sin señal, en orden y con su fecha original.
    Una carga rechazada queda en la cola con su error y no frena a las siguientes."""
    resultados = []
    for item in pendientes(con, usuario_id, solo_sin_error=not reintentar_errores):
        try:
            with atomico(con, "envio"):
                r = recibir(con, item["uuid"], item["operacion"], json.loads(item["payload"]), usuario_id)
                con.execute("UPDATE cola_local SET enviado_en = ?, error = NULL WHERE id_cola = ?",
                            (reloj.ahora_txt(con), item["id_cola"]))
            resultados.append({"id_cola": item["id_cola"], "ok": True, "mensaje": r["mensaje"]})
        except Exception as e:  # se guarda el error y se sigue con el resto
            con.execute("UPDATE cola_local SET error = ? WHERE id_cola = ?", (str(e), item["id_cola"]))
            resultados.append({"id_cola": item["id_cola"], "ok": False, "mensaje": str(e)})
        con.commit()
    return resultados
