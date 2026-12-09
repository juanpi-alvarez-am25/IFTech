"""Validación humana de eventos extraídos de noticias (H12).

Solo los usuarios con rol 'validador' o 'jefe' pueden aprobar. La pantalla está en
la app (página "Validar noticias"); acá está la lógica para poder testearla.
"""
from nucleo import reloj
from nucleo.db import fila, filas

ROLES_VALIDADORES = ("validador", "jefe")


def pendientes(con) -> list[dict]:
    return filas(con, """
        SELECT e.*, t.nombre AS tramo, f.nombre AS medio
        FROM evento_fuente e JOIN tramo t ON t.id_tramo = e.tramo_id
        LEFT JOIN fuente f ON f.id_fuente = e.fuente_id
        WHERE e.validado = 0 AND e.estado = 'vigente'
        ORDER BY e.fecha_fuente DESC""")


def revisados(con, limite: int = 10) -> list[dict]:
    return filas(con, """
        SELECT e.id_evento, e.tipo, e.estado, e.validado, e.revisado_en, t.nombre AS tramo, c.nombre AS revisor
        FROM evento_fuente e JOIN tramo t ON t.id_tramo = e.tramo_id
        LEFT JOIN chofer c ON c.id_chofer = e.revisado_por
        WHERE e.revisado_por IS NOT NULL ORDER BY e.revisado_en DESC LIMIT ?""", (limite,))


def _revisor(con, revisor_id: int) -> None:
    persona = fila(con, "SELECT rol FROM chofer WHERE id_chofer = ?", (revisor_id,))
    if not persona or persona["rol"] not in ROLES_VALIDADORES:
        raise PermissionError("Solo un validador o el jefe de tráfico puede revisar noticias")


def aprobar(con, id_evento: str, revisor_id: int) -> None:
    _revisor(con, revisor_id)
    con.execute("UPDATE evento_fuente SET validado = 1, revisado_por = ?, revisado_en = ? WHERE id_evento = ?",
                (revisor_id, reloj.ahora_txt(con), id_evento))
    con.commit()


def descartar(con, id_evento: str, revisor_id: int) -> None:
    _revisor(con, revisor_id)
    con.execute("""UPDATE evento_fuente SET estado = 'cerrado', motivo_cierre = 'descartado',
                   revisado_por = ?, revisado_en = ? WHERE id_evento = ?""",
                (revisor_id, reloj.ahora_txt(con), id_evento))
    con.commit()
