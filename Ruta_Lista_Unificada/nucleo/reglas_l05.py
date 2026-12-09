"""Reglas de flota (L05).

El puntaje de riesgo, los motivos y el bloqueo de salida se calculan en las vistas
v_unidad_motivo y v_unidad_puntaje (H10, H11). Acá están las acciones:
cargar un checklist, cargar una entrada de taller y clasificar registros con IA-2.
"""
from datetime import date

from . import config, ia, reloj
from .db import atomico, fila, filas


def ranking(con) -> list[dict]:
    return filas(con, """
        SELECT p.id_unidad, p.patente, p.puntaje, p.no_puede_salir, p.banda, p.motivos,
               u.marca_modelo, u.km_actual, u.km_ultimo_servicio
        FROM v_unidad_puntaje p JOIN unidad u ON u.id_unidad = p.id_unidad
        WHERE u.activa = 1
        ORDER BY p.no_puede_salir DESC, p.puntaje DESC, p.id_unidad""")


def motivos(con, unidad_id: int) -> list[dict]:
    return filas(con, "SELECT puntos, bloquea, motivo FROM v_unidad_motivo WHERE unidad_id = ? ORDER BY bloquea DESC, puntos DESC",
                 (unidad_id,))


def ficha(con, unidad_id: int) -> dict:
    ahora = reloj.ahora_txt(con)
    ventana = con.execute("SELECT valor FROM parametro WHERE clave = 'doc_ventana_dias'").fetchone()[0]
    return {
        "unidad": fila(con, "SELECT * FROM unidad WHERE id_unidad = ?", (unidad_id,)),
        "puntaje": fila(con, "SELECT * FROM v_unidad_puntaje WHERE id_unidad = ?", (unidad_id,)),
        "motivos": motivos(con, unidad_id),
        "documentos": filas(con, """
            SELECT id_documento, tipo, vence,
                   CASE WHEN date(vence) < date(:ahora) THEN 'vencido'
                        WHEN tipo = 'rto' THEN 'vigente'
                        WHEN date(vence) <= date(:ahora, '+' || :ventana || ' days') THEN 'por_vencer'
                        ELSE 'vigente' END AS estado,
                   (date(vence) >= date(:ahora) AND
                    date(vence) <= date(:ahora, '+' || :ventana || ' days')) AS aviso_por_vencer
            FROM documento WHERE unidad_id = :u ORDER BY vence""",
            {"ahora": ahora, "ventana": ventana, "u": unidad_id}),
        "registros": filas(con, """
            SELECT id_registro, origen, componente, componente_origen, fecha, descripcion, estado
            FROM registro_unidad WHERE unidad_id = ? ORDER BY date(fecha) DESC, id_registro DESC""", (unidad_id,)),
        "checklist": fila(con, """
            SELECT k.*, c.nombre AS chofer FROM checklist k LEFT JOIN chofer c ON c.id_chofer = k.chofer_id
            WHERE k.unidad_id = ? ORDER BY datetime(k.fecha) DESC, k.id_checklist DESC LIMIT 1""", (unidad_id,)),
    }


def registrar_checklist(con, unidad_id: int, chofer_id: int, items: dict, fecha: str | None = None,
                        confirmar: bool = True) -> dict:
    """items: {'tiene_gato': True, ...}. Cada ítem que no pasa deja un registro en la ficha de la unidad.
    El checklist y sus registros entran juntos o no entra ninguno."""
    fecha = fecha or reloj.ahora_txt(con)
    desconocidos = set(items) - set(config.ITEMS_CHECKLIST)
    if desconocidos:
        raise ValueError(f"Ítems de checklist desconocidos: {', '.join(sorted(desconocidos))}")
    valores = {k: 1 if items.get(k, False) else 0 for k in config.ITEMS_CHECKLIST}
    faltantes = []
    with atomico(con, "checklist"):
        cur = con.execute(
            f"""INSERT INTO checklist (unidad_id, chofer_id, fecha, {", ".join(valores)})
                VALUES (?, ?, ?, {", ".join("?" * len(valores))})""",
            (unidad_id, chofer_id, fecha, *valores.values()))
        id_checklist = cur.lastrowid
        for columna, ok in valores.items():
            if ok:
                continue
            etiqueta, componente = config.ITEMS_CHECKLIST[columna]
            faltantes.append(etiqueta)
            verbo = "Falla en" if columna in config.ITEMS_DE_ESTADO else "Falta"
            con.execute(
                """INSERT INTO registro_unidad (unidad_id, checklist_id, origen, componente, componente_origen,
                                                fecha, descripcion, estado)
                   VALUES (?, ?, 'checklist', ?, 'manual', date(?), ?, 'abierto')""",
                (unidad_id, id_checklist, componente, fecha, f"{verbo} {etiqueta.lower()} en el checklist pre-viaje"))
    if confirmar:
        con.commit()
    return {"id_checklist": id_checklist, "faltantes": faltantes,
            "puntaje": fila(con, "SELECT * FROM v_unidad_puntaje WHERE id_unidad = ?", (unidad_id,)),
            "motivos": motivos(con, unidad_id)}


def registrar_taller(con, unidad_id: int, texto: str, fecha: str | None = None, cerrado: bool = True) -> dict:
    """Entrada del taller en texto libre. IA-2 decide el componente; queda guardado quién lo decidió."""
    texto = (texto or "").strip()
    if not texto:
        raise ValueError("La entrada de taller no puede estar vacía")
    clasif, origen = ia.clasificar_registro(texto)
    cur = con.execute(
        """INSERT INTO registro_unidad (unidad_id, origen, componente, componente_origen, fecha, descripcion, estado)
           VALUES (?, 'taller', ?, ?, date(?), ?, ?)""",
        (unidad_id, clasif.componente, origen if clasif.componente else None,
         fecha or reloj.ahora_txt(con), texto, "cerrado" if cerrado else "abierto"))
    con.commit()
    return {"id_registro": cur.lastrowid, "componente": clasif.componente,
            "naturaleza": clasif.naturaleza, "origen": origen}


def clasificar_pendientes(con) -> int:
    """Pasa IA-2 sobre los registros sin componente. Devuelve cuántos pudo clasificar."""
    hechos = 0
    for r in filas(con, "SELECT id_registro, descripcion FROM v_registro_sin_clasificar"):
        clasif, origen = ia.clasificar_registro(r["descripcion"] or "")
        if clasif.componente:
            con.execute("UPDATE registro_unidad SET componente = ?, componente_origen = ? WHERE id_registro = ?",
                        (clasif.componente, origen, r["id_registro"]))
            hechos += 1
    con.commit()
    return hechos


def corregir_componente(con, id_registro: int, componente: str) -> None:
    if componente not in config.COMPONENTES:
        raise ValueError("Componente inválido")
    con.execute("UPDATE registro_unidad SET componente = ?, componente_origen = 'manual' WHERE id_registro = ?",
                (componente, id_registro))
    con.commit()


def cerrar_registro(con, id_registro: int) -> None:
    con.execute("UPDATE registro_unidad SET estado = 'cerrado' WHERE id_registro = ?", (id_registro,))
    con.commit()


def registrar_rto(con, unidad_id: int, vencimiento: date | str) -> None:
    """Reemplaza la RTO actual sin alterar otros documentos; vigente hasta fin del día indicado."""
    try:
        fecha = date.fromisoformat(str(vencimiento))
    except (ValueError, TypeError):
        raise ValueError("Ingresá una fecha de vencimiento válida.") from None
    if fecha < reloj.ahora(con).date():
        raise ValueError("La nueva RTO no puede tener una fecha ya vencida.")
    if fila(con, "SELECT id_unidad FROM unidad WHERE id_unidad = ?", (unidad_id,)) is None:
        raise ValueError("La unidad no existe.")
    con.execute("SAVEPOINT renovar_rto")
    try:
        actual = fila(con, "SELECT id_documento FROM documento WHERE unidad_id = ? AND tipo = 'rto' ORDER BY id_documento LIMIT 1", (unidad_id,))
        if actual:
            con.execute("UPDATE documento SET vence = ? WHERE id_documento = ?", (fecha.isoformat(), actual["id_documento"]))
            con.execute("DELETE FROM documento WHERE unidad_id = ? AND tipo = 'rto' AND id_documento <> ?", (unidad_id, actual["id_documento"]))
        else:
            con.execute("INSERT INTO documento (unidad_id, tipo, vence) VALUES (?, 'rto', ?)", (unidad_id, fecha.isoformat()))
        con.execute("RELEASE SAVEPOINT renovar_rto")
    except Exception:
        con.execute("ROLLBACK TO SAVEPOINT renovar_rto")
        con.execute("RELEASE SAVEPOINT renovar_rto")
        raise


def registrar_documento(con, unidad_id: int, tipo: str, vencimiento: date | str) -> None:
    """Carga o renueva un documento de la unidad (seguro, habilitación, RTO...). Reemplaza el
    vigente del mismo tipo sin tocar los demás; usa el reloj compartido para validar la fecha."""
    if tipo == "rto":
        registrar_rto(con, unidad_id, vencimiento)
        con.commit()
        return
    if tipo not in config.TIPOS_DOCUMENTO:
        raise ValueError("Tipo de documento inválido.")
    try:
        fecha = date.fromisoformat(str(vencimiento))
    except (ValueError, TypeError):
        raise ValueError("Ingresá una fecha de vencimiento válida.") from None
    if fecha < reloj.ahora(con).date():
        raise ValueError("El documento no puede tener una fecha ya vencida.")
    if fila(con, "SELECT id_unidad FROM unidad WHERE id_unidad = ?", (unidad_id,)) is None:
        raise ValueError("La unidad no existe.")
    with atomico(con, "renovar_documento"):
        actual = fila(con, "SELECT id_documento FROM documento WHERE unidad_id = ? AND tipo = ? ORDER BY id_documento LIMIT 1",
                      (unidad_id, tipo))
        if actual:
            con.execute("UPDATE documento SET vence = ? WHERE id_documento = ?", (fecha.isoformat(), actual["id_documento"]))
            con.execute("DELETE FROM documento WHERE unidad_id = ? AND tipo = ? AND id_documento <> ?",
                        (unidad_id, tipo, actual["id_documento"]))
        else:
            con.execute("INSERT INTO documento (unidad_id, tipo, vence) VALUES (?, ?, ?)", (unidad_id, tipo, fecha.isoformat()))
    con.commit()
