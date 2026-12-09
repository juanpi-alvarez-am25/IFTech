"""Reglas del estado de caminos (L18).

Casi todo el cálculo vive en la base (vistas y triggers de schema.sql):
- v_tramo_estado      -> color de cada tramo (rojo > amarillo > gris > verde)
- v_ruta_tiempo       -> tiempo + penalización de cada ruta, y si está bloqueada
- v_ruta_recomendada  -> la ruta más corta no bloqueada por locación
- triggers            -> vencimientos, confirmaciones y liberaciones

Este módulo solo decide QUÉ insertar cuando un chofer reporta (H4: ¿es un evento
nuevo o confirma uno existente?) y arma las consultas que usa la pantalla.
"""
from . import config, ia, reloj
from .db import atomico, fila, filas
from .modelos import ReporteEntrada

CONSULTA_COINCIDENCIA = """
SELECT id_reporte FROM reporte r
WHERE r.tramo_id = :tramo AND r.tipo = :tipo
  AND r.estado IN ('pendiente','confirmado','posiblemente_liberado')
  AND datetime(r.vence_en) > datetime(:ahora)
  AND r.chofer_id <> :chofer
  AND NOT EXISTS (SELECT 1 FROM confirmacion c WHERE c.reporte_id = r.id_reporte AND c.chofer_id = :chofer)
  AND (:km IS NULL OR r.km IS NULL
       OR abs(r.km - :km) <= (SELECT CAST(valor AS REAL) FROM parametro WHERE clave = 'coincidencia_km'))
ORDER BY r.creado_en
LIMIT 1
"""

CONSULTA_YA_REPORTADO = """
SELECT r.id_reporte FROM reporte r
WHERE r.tramo_id = :tramo AND r.tipo = :tipo
  AND r.estado IN ('pendiente','confirmado','posiblemente_liberado')
  AND datetime(r.vence_en) > datetime(:ahora)
  AND (r.chofer_id = :chofer
       OR EXISTS (SELECT 1 FROM confirmacion c WHERE c.reporte_id = r.id_reporte AND c.chofer_id = :chofer))
LIMIT 1
"""


def registrar_reporte(con, chofer_id: int, tramo_id: int, tipo: str, km: float | None = None,
                      comentario: str | None = None, unidad_id: int | None = None,
                      foto: str | None = None, fecha: str | None = None, confirmar: bool = True) -> dict:
    """Guarda un reporte de chofer aplicando H3, H4 y H5. Devuelve qué pasó, para mostrarlo.

    Todas las escrituras (reporte, confirmación, registro de daño) entran juntas o no entra
    ninguna. Con confirmar=False no se hace commit: lo usa la sincronización, que guarda el
    recibo de la carga en la misma transacción."""
    persona = fila(con, "SELECT activo FROM chofer WHERE id_chofer = ?", (chofer_id,))
    if persona is None or not persona["activo"]:
        raise ValueError("El chofer no existe o está dado de baja.")
    with atomico(con, "reporte"):
        resultado = _registrar_reporte(con, chofer_id, tramo_id, tipo, km, comentario, unidad_id, foto, fecha)
    if confirmar:
        con.commit()
    return resultado


def _registrar_reporte(con, chofer_id, tramo_id, tipo, km, comentario, unidad_id, foto, fecha) -> dict:
    entrada = ReporteEntrada(chofer_id=chofer_id, tramo_id=tramo_id, tipo=tipo, km=km,
                             comentario=(comentario or None), unidad_id=unidad_id, foto=foto)
    fecha = fecha or reloj.ahora_txt(con)
    claves = {"tramo": entrada.tramo_id, "tipo": entrada.tipo, "ahora": fecha,
              "chofer": entrada.chofer_id, "km": entrada.km}

    if entrada.tipo in config.TIPOS_EVENTO:
        ya = con.execute(CONSULTA_YA_REPORTADO, claves).fetchone()
        if ya:
            return {"accion": "ya_reportado", "ref": f"rep-{ya[0]}",
                    "mensaje": "Ya habías reportado o confirmado este evento. No se cuenta dos veces."}
        existente = con.execute(CONSULTA_COINCIDENCIA, claves).fetchone()
        if existente:
            con.execute("INSERT INTO confirmacion (reporte_id, chofer_id, fecha) VALUES (?, ?, ?)",
                        (existente[0], entrada.chofer_id, fecha))
            return {"accion": "confirmado", "ref": f"rep-{existente[0]}",
                    "mensaje": "Coincide con un reporte de otro chofer: el tramo pasa a ROJO (confirmado)."}

    cur = con.execute(
        """INSERT INTO reporte (tramo_id, chofer_id, unidad_id, tipo, km, creado_en, foto, comentario)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (entrada.tramo_id, entrada.chofer_id, entrada.unidad_id, entrada.tipo, entrada.km,
         fecha, entrada.foto, entrada.comentario))
    id_reporte = cur.lastrowid
    ref = f"rep-{id_reporte}"

    if entrada.tipo == "dano_unidad":
        texto = entrada.comentario or "Daño informado por el chofer sin descripción"
        clasif, origen = ia.clasificar_registro(texto)
        con.execute(
            """INSERT INTO registro_unidad (unidad_id, reporte_id, origen, componente, componente_origen,
                                            fecha, descripcion, foto, estado)
               VALUES (?, ?, 'chofer', ?, ?, date(?), ?, ?, 'abierto')""",
            (entrada.unidad_id, id_reporte, clasif.componente,
             origen if clasif.componente else None, fecha, texto, entrada.foto))
        comp = config.ETIQUETA_COMPONENTE.get(clasif.componente, "sin clasificar")
        return {"accion": "dano", "ref": ref, "origen_ia": origen,
                "mensaje": f"Daño registrado en la ficha de la unidad. Componente: {comp} ({origen})."}

    if entrada.tipo in ("sin_novedad", "liberado"):
        n = con.execute("SELECT COUNT(*) FROM liberacion WHERE reporte_origen_id = ?", (id_reporte,)).fetchone()[0]
        detalle = (f" Sumó una liberación a {n} evento(s) activo(s); se cierran con 2 choferes distintos."
                   if n else "")
        return {"accion": "informativo", "ref": ref,
                "mensaje": "Gracias: el tramo queda verificado ahora." + detalle}

    return {"accion": "nuevo", "ref": ref,
            "mensaje": "Reporte nuevo: el tramo pasa a AMARILLO hasta que otro chofer lo confirme."}


def reportes_recientes(con, tramo_id: int, limite: int = 8) -> list[dict]:
    return filas(con, """
        SELECT r.id_reporte, r.tipo, r.km, r.estado, r.creado_en, r.comentario, r.foto, c.nombre AS chofer
        FROM reporte r JOIN chofer c ON c.id_chofer = r.chofer_id
        WHERE r.tramo_id = ? ORDER BY datetime(r.creado_en) DESC LIMIT ?""", (tramo_id, limite))


def detalle_reporte(con, id_reporte: int) -> dict | None:
    return fila(con, "SELECT * FROM reporte WHERE id_reporte = ?", (id_reporte,))
