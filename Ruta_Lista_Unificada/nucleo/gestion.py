"""Administración que hace logística: choferes y sus usuarios, unidades, locaciones y tramos.

Cada función recibe quién la pide (actor_id) y comprueba que sea de logística antes de
tocar nada. Las altas con varias escrituras entran completas o no entran, y cada una
deja una línea en la tabla auditoria.
"""
import json
import re
from datetime import date, datetime, timezone

from . import auth, config
from .db import atomico, fila, filas

PATENTE = re.compile(r"^(?:[A-Z]{2}\d{3}[A-Z]{2}|[A-Z]{3}\d{3})$")


def _auditar(con, actor_id: int, accion: str, detalle: str) -> None:
    con.execute("INSERT INTO auditoria (usuario_id, accion, detalle, fecha) VALUES (?, ?, ?, ?)",
                (actor_id, accion, detalle, datetime.now(timezone.utc).isoformat()))


def _texto(valor, campo: str, maximo: int = 80, obligatorio: bool = True) -> str | None:
    valor = (valor or "").strip()
    if not valor:
        if obligatorio:
            raise ValueError(f"Completá {campo}.")
        return None
    if len(valor) > maximo:
        raise ValueError(f"{campo.capitalize()} admite hasta {maximo} caracteres.")
    return valor


def _fecha(valor, campo: str, obligatorio: bool = False) -> str | None:
    if valor in (None, ""):
        if obligatorio:
            raise ValueError(f"Completá {campo}.")
        return None
    try:
        return date.fromisoformat(str(valor)).isoformat()
    except ValueError:
        raise ValueError(f"{campo.capitalize()} no es una fecha válida.") from None


# ---------------- Choferes y usuarios ----------------

def listar_choferes(con) -> list[dict]:
    return filas(con, """
        SELECT c.id_chofer, c.nombre, c.legajo, c.vence_licencia, c.activo,
               u.id_usuario, u.usuario, u.debe_cambiar_clave, u.activo AS usuario_activo
        FROM chofer c LEFT JOIN usuario u ON u.chofer_id = c.id_chofer
        WHERE c.rol = 'chofer' ORDER BY c.activo DESC, c.nombre""")


def crear_chofer(con, actor_id: int, nombre: str, legajo: str | None = None, vence_licencia=None,
                 usuario: str | None = None, clave: str | None = None) -> dict:
    """Da de alta un chofer y, si se indica, su usuario y contraseña inicial, todo junto."""
    auth.exigir_rol(con, actor_id, "logistica")
    nombre = _texto(nombre, "el nombre")
    legajo = _texto(legajo, "el legajo", 20, obligatorio=False)
    licencia = _fecha(vence_licencia, "el vencimiento de la licencia")
    if legajo and fila(con, "SELECT 1 FROM chofer WHERE legajo = ?", (legajo,)):
        raise ValueError(f"Ya hay una persona con el legajo {legajo}.")
    with atomico(con, "alta_chofer"):
        cur = con.execute("INSERT INTO chofer (nombre, legajo, vence_licencia, rol) VALUES (?, ?, ?, 'chofer')",
                          (nombre, legajo, licencia))
        id_chofer, id_usuario = cur.lastrowid, None
        if usuario or clave:
            id_usuario = auth.crear_usuario(con, usuario or "", clave or "", "chofer", id_chofer,
                                            creado_por=actor_id, confirmar=False)
        _auditar(con, actor_id, "alta_chofer", f"chofer {id_chofer} · {nombre}" + (f" · usuario {usuario}" if id_usuario else ""))
    con.commit()
    return {"id_chofer": id_chofer, "id_usuario": id_usuario}


def crear_usuario_de_chofer(con, actor_id: int, chofer_id: int, usuario: str, clave: str) -> int:
    auth.exigir_rol(con, actor_id, "logistica")
    persona = fila(con, "SELECT rol, activo FROM chofer WHERE id_chofer = ?", (chofer_id,))
    if persona is None or persona["rol"] != "chofer":
        raise ValueError("El chofer no existe.")
    if not persona["activo"]:
        raise ValueError("El chofer está dado de baja.")
    with atomico(con, "alta_usuario"):
        id_usuario = auth.crear_usuario(con, usuario, clave, "chofer", chofer_id, creado_por=actor_id, confirmar=False)
        _auditar(con, actor_id, "alta_usuario", f"chofer {chofer_id} · usuario {usuario}")
    con.commit()
    return id_usuario


def editar_chofer(con, actor_id: int, chofer_id: int, nombre: str, legajo: str | None, vence_licencia) -> None:
    auth.exigir_rol(con, actor_id, "logistica")
    nombre = _texto(nombre, "el nombre")
    legajo = _texto(legajo, "el legajo", 20, obligatorio=False)
    licencia = _fecha(vence_licencia, "el vencimiento de la licencia")
    if fila(con, "SELECT 1 FROM chofer WHERE id_chofer = ? AND rol = 'chofer'", (chofer_id,)) is None:
        raise ValueError("El chofer no existe.")
    if legajo and fila(con, "SELECT 1 FROM chofer WHERE legajo = ? AND id_chofer <> ?", (legajo, chofer_id)):
        raise ValueError(f"Ya hay una persona con el legajo {legajo}.")
    with atomico(con, "editar_chofer"):
        con.execute("UPDATE chofer SET nombre = ?, legajo = ?, vence_licencia = ? WHERE id_chofer = ?",
                    (nombre, legajo, licencia, chofer_id))
        _auditar(con, actor_id, "editar_chofer", f"chofer {chofer_id}")
    con.commit()


def activar_chofer(con, actor_id: int, chofer_id: int, activo: bool) -> None:
    """Baja o reactivación. La baja no borra historial: bloquea el ingreso y cierra sus sesiones."""
    auth.exigir_rol(con, actor_id, "logistica")
    if fila(con, "SELECT 1 FROM chofer WHERE id_chofer = ? AND rol = 'chofer'", (chofer_id,)) is None:
        raise ValueError("El chofer no existe.")
    with atomico(con, "activar_chofer"):
        con.execute("UPDATE chofer SET activo = ? WHERE id_chofer = ?", (1 if activo else 0, chofer_id))
        con.execute("UPDATE usuario SET activo = ? WHERE chofer_id = ?", (1 if activo else 0, chofer_id))
        if not activo:
            con.execute("DELETE FROM sesion WHERE usuario_id IN (SELECT id_usuario FROM usuario WHERE chofer_id = ?)", (chofer_id,))
        _auditar(con, actor_id, "reactivar_chofer" if activo else "baja_chofer", f"chofer {chofer_id}")
    con.commit()


# ---------------- Unidades ----------------

def normalizar_patente(patente: str) -> str:
    patente = re.sub(r"[\s.\-]", "", patente or "").upper()
    if not PATENTE.match(patente):
        raise ValueError("La patente debe tener formato AB123CD o ABC123.")
    return patente


def _kilometros(km_actual, km_ultimo_servicio) -> tuple[int, int]:
    try:
        actual, servicio = int(km_actual), int(km_ultimo_servicio)
    except (TypeError, ValueError):
        raise ValueError("Los kilómetros deben ser números enteros.") from None
    if actual < 0 or servicio < 0:
        raise ValueError("Los kilómetros no pueden ser negativos.")
    if servicio > actual:
        raise ValueError("El kilometraje del último servicio no puede superar el actual.")
    return actual, servicio


def listar_unidades(con) -> list[dict]:
    return filas(con, "SELECT * FROM unidad ORDER BY activa DESC, patente")


def crear_unidad(con, actor_id: int, patente: str, marca_modelo: str | None = None, km_actual=0,
                 km_ultimo_servicio=0, documentos: dict | None = None) -> int:
    """documentos: {'rto': '2027-05-01', 'seguro': ...}. La unidad y sus vencimientos entran juntos."""
    auth.exigir_rol(con, actor_id, "logistica")
    patente = normalizar_patente(patente)
    marca = _texto(marca_modelo, "la marca y modelo", 60, obligatorio=False)
    actual, servicio = _kilometros(km_actual, km_ultimo_servicio)
    if fila(con, "SELECT 1 FROM unidad WHERE patente = ?", (patente,)):
        raise ValueError(f"La patente {patente} ya está cargada.")
    vencimientos = {}
    for tipo, vence in (documentos or {}).items():
        if tipo not in config.TIPOS_DOCUMENTO:
            raise ValueError("Tipo de documento inválido.")
        if vence:
            vencimientos[tipo] = _fecha(vence, f"el vencimiento de {config.TIPOS_DOCUMENTO[tipo]}")
    with atomico(con, "alta_unidad"):
        cur = con.execute("INSERT INTO unidad (patente, marca_modelo, km_actual, km_ultimo_servicio) VALUES (?, ?, ?, ?)",
                          (patente, marca, actual, servicio))
        id_unidad = cur.lastrowid
        con.executemany("INSERT INTO documento (unidad_id, tipo, vence) VALUES (?, ?, ?)",
                        [(id_unidad, tipo, vence) for tipo, vence in vencimientos.items()])
        _auditar(con, actor_id, "alta_unidad", f"unidad {id_unidad} · {patente}")
    con.commit()
    return id_unidad


def actualizar_unidad(con, actor_id: int, unidad_id: int, marca_modelo: str | None, km_actual, km_ultimo_servicio) -> None:
    auth.exigir_rol(con, actor_id, "logistica")
    marca = _texto(marca_modelo, "la marca y modelo", 60, obligatorio=False)
    actual, servicio = _kilometros(km_actual, km_ultimo_servicio)
    if fila(con, "SELECT 1 FROM unidad WHERE id_unidad = ?", (unidad_id,)) is None:
        raise ValueError("La unidad no existe.")
    with atomico(con, "editar_unidad"):
        con.execute("UPDATE unidad SET marca_modelo = ?, km_actual = ?, km_ultimo_servicio = ? WHERE id_unidad = ?",
                    (marca, actual, servicio, unidad_id))
        _auditar(con, actor_id, "editar_unidad", f"unidad {unidad_id}")
    con.commit()


def activar_unidad(con, actor_id: int, unidad_id: int, activa: bool) -> None:
    auth.exigir_rol(con, actor_id, "logistica")
    if fila(con, "SELECT 1 FROM unidad WHERE id_unidad = ?", (unidad_id,)) is None:
        raise ValueError("La unidad no existe.")
    with atomico(con, "activar_unidad"):
        con.execute("UPDATE unidad SET activa = ? WHERE id_unidad = ?", (1 if activa else 0, unidad_id))
        _auditar(con, actor_id, "reactivar_unidad" if activa else "baja_unidad", f"unidad {unidad_id}")
    con.commit()


# ---------------- Locaciones y tramos ----------------

def _coordenada(punto, campo: str) -> tuple[float, float]:
    try:
        lat, lon = float(punto[0]), float(punto[1])
    except (TypeError, ValueError, IndexError):
        raise ValueError(f"Completá latitud y longitud de {campo}.") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError(f"Las coordenadas de {campo} están fuera de rango.")
    return lat, lon


def crear_locacion(con, actor_id: int, nombre: str, yacimiento: str | None, lat, lon) -> int:
    auth.exigir_rol(con, actor_id, "logistica")
    nombre = _texto(nombre, "el nombre de la locación")
    yacimiento = _texto(yacimiento, "el yacimiento", obligatorio=False)
    lat, lon = _coordenada((lat, lon), "la locación")
    if fila(con, "SELECT 1 FROM locacion WHERE nombre = ?", (nombre,)):
        raise ValueError("Ya hay una locación con ese nombre.")
    with atomico(con, "alta_locacion"):
        cur = con.execute("INSERT INTO locacion (nombre, yacimiento, lat, lon) VALUES (?, ?, ?, ?)", (nombre, yacimiento, lat, lon))
        _auditar(con, actor_id, "alta_locacion", f"locación {cur.lastrowid} · {nombre}")
    con.commit()
    return cur.lastrowid


def trazar(inicio, fin, intermedios=None) -> str:
    """Arma la línea del mapa (GeoJSON LineString, [longitud, latitud]) a partir de los puntos."""
    puntos = [_coordenada(inicio, "el inicio"),
              *(_coordenada(p, "un punto intermedio") for p in (intermedios or [])),
              _coordenada(fin, "el fin")]
    if puntos[0] == puntos[-1]:
        raise ValueError("El inicio y el fin del tramo no pueden ser el mismo punto.")
    return json.dumps({"type": "LineString", "coordinates": [[lon, lat] for lat, lon in puntos]})


def crear_tramo(con, actor_id: int, nombre: str, locacion_id: int, superficie: str, inicio, fin,
                intermedios=None, ruta_vial: str | None = None, km_inicio=None, km_fin=None,
                ruta_id: int | None = None, nueva_ruta: dict | None = None) -> dict:
    """Alta de un tramo con su trazo en el mapa. Opcionalmente lo suma al final de una ruta
    existente (ruta_id) o crea una ruta nueva hacia la locación (nueva_ruta = {nombre, tiempo_base_min})."""
    auth.exigir_rol(con, actor_id, "logistica")
    nombre = _texto(nombre, "el nombre del tramo")
    ruta_vial = _texto(ruta_vial, "la ruta", 40, obligatorio=False)
    if superficie not in config.SUPERFICIES:
        raise ValueError("Elegí la superficie: asfalto, ripio o tierra.")
    if fila(con, "SELECT 1 FROM locacion WHERE id_locacion = ?", (locacion_id,)) is None:
        raise ValueError("La locación no existe.")
    if fila(con, "SELECT 1 FROM tramo WHERE nombre = ?", (nombre,)):
        raise ValueError("Ya hay un tramo con ese nombre.")
    if (km_inicio is None) != (km_fin is None):
        raise ValueError("Completá los dos kilómetros o ninguno.")
    if km_inicio is not None and not (0 <= float(km_inicio) < float(km_fin)):
        raise ValueError("El kilómetro final tiene que ser mayor que el inicial.")
    geojson = trazar(inicio, fin, intermedios)
    if ruta_id is not None and nueva_ruta:
        raise ValueError("Elegí una ruta existente o una nueva, no las dos.")
    if ruta_id is not None and fila(con, "SELECT 1 FROM ruta WHERE id_ruta = ? AND locacion_id = ?", (ruta_id, locacion_id)) is None:
        raise ValueError("La ruta elegida no llega a esa locación.")
    if nueva_ruta:
        nombre_ruta = _texto(nueva_ruta.get("nombre"), "el nombre de la ruta")
        try:
            minutos = int(nueva_ruta.get("tiempo_base_min"))
        except (TypeError, ValueError):
            raise ValueError("Indicá cuántos minutos lleva la ruta nueva.") from None
        if not 1 <= minutos <= 1440:
            raise ValueError("El tiempo de la ruta debe estar entre 1 y 1440 minutos.")
    with atomico(con, "alta_tramo"):
        cur = con.execute(
            """INSERT INTO tramo (locacion_id, nombre, ruta_vial, km_inicio, km_fin, superficie, geojson)
               VALUES (?, ?, ?, ?, ?, ?, ?)""", (locacion_id, nombre, ruta_vial, km_inicio, km_fin, superficie, geojson))
        id_tramo = cur.lastrowid
        if nueva_ruta:
            ruta_id = con.execute("INSERT INTO ruta (locacion_id, nombre, tiempo_base_min) VALUES (?, ?, ?)",
                                  (locacion_id, nombre_ruta, minutos)).lastrowid
        if ruta_id is not None:
            orden = con.execute("SELECT COALESCE(MAX(orden), 0) + 1 FROM ruta_tramo WHERE ruta_id = ?", (ruta_id,)).fetchone()[0]
            con.execute("INSERT INTO ruta_tramo (ruta_id, tramo_id, orden) VALUES (?, ?, ?)", (ruta_id, id_tramo, orden))
        _auditar(con, actor_id, "alta_tramo", f"tramo {id_tramo} · {nombre}")
    con.commit()
    return {"id_tramo": id_tramo, "ruta_id": ruta_id}


def listar_tramos(con) -> list[dict]:
    return filas(con, """
        SELECT t.id_tramo, t.nombre, t.ruta_vial, t.km_inicio, t.km_fin, t.superficie, l.nombre AS locacion,
               (SELECT group_concat(r.nombre, ', ') FROM ruta_tramo rt JOIN ruta r ON r.id_ruta = rt.ruta_id
                 WHERE rt.tramo_id = t.id_tramo) AS rutas
        FROM tramo t LEFT JOIN locacion l ON l.id_locacion = t.locacion_id ORDER BY t.id_tramo""")
