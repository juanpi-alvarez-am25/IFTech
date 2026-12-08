"""Reglas de flota (L05).

El puntaje de riesgo, los motivos y el bloqueo de salida se calculan en las vistas
v_unidad_motivo y v_unidad_puntaje (H10, H11). Acá están las acciones:
cargar un checklist, cargar una entrada de taller y clasificar registros con IA-2.
"""
from . import config, ia, reloj
from .db import fila, filas


def ranking(con) -> list[dict]:
    return filas(con, """
        SELECT p.id_unidad, p.patente, p.puntaje, p.no_puede_salir, p.banda, p.motivos,
               u.marca_modelo, u.km_actual, u.km_ultimo_servicio
        FROM v_unidad_puntaje p JOIN unidad u ON u.id_unidad = p.id_unidad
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
            SELECT tipo, vence,
                   CASE WHEN date(vence) < date(:ahora) THEN 'vencido'
                        WHEN date(vence) <= date(:ahora, '+' || :ventana || ' days') THEN 'por_vencer'
                        ELSE 'vigente' END AS estado
            FROM documento WHERE unidad_id = :u ORDER BY vence""",
            {"ahora": ahora, "ventana": ventana, "u": unidad_id}),
        "registros": filas(con, """
            SELECT id_registro, origen, componente, componente_origen, fecha, descripcion, estado
            FROM registro_unidad WHERE unidad_id = ? ORDER BY date(fecha) DESC, id_registro DESC""", (unidad_id,)),
        "checklist": fila(con, """
            SELECT k.*, c.nombre AS chofer FROM checklist k LEFT JOIN chofer c ON c.id_chofer = k.chofer_id
            WHERE k.unidad_id = ? ORDER BY datetime(k.fecha) DESC, k.id_checklist DESC LIMIT 1""", (unidad_id,)),
    }


def registrar_checklist(con, unidad_id: int, chofer_id: int, items: dict, fecha: str | None = None) -> dict:
    """items: {'tiene_gato': True, ...}. Cada faltante deja un registro en la ficha de la unidad."""
    fecha = fecha or reloj.ahora_txt(con)
    valores = {k: 1 if items.get(k, False) else 0 for k in config.ITEMS_CHECKLIST}
    cur = con.execute(
        f"""INSERT INTO checklist (unidad_id, chofer_id, fecha, {", ".join(valores)})
            VALUES (?, ?, ?, {", ".join("?" * len(valores))})""",
        (unidad_id, chofer_id, fecha, *valores.values()))
    id_checklist = cur.lastrowid
    faltantes = []
    for columna, ok in valores.items():
        if ok:
            continue
        etiqueta, componente = config.ITEMS_CHECKLIST[columna]
        faltantes.append(etiqueta)
        con.execute(
            """INSERT INTO registro_unidad (unidad_id, checklist_id, origen, componente, componente_origen,
                                            fecha, descripcion, estado)
               VALUES (?, ?, 'checklist', ?, 'manual', date(?), ?, 'abierto')""",
            (unidad_id, id_checklist, componente, fecha, f"Falta {etiqueta.lower()} en el checklist pre-viaje"))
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
