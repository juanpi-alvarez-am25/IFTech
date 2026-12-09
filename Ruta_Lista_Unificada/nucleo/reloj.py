"""Reloj de demo (H18). Toda la lógica pregunta la hora acá, nunca a datetime.now().
La hora vive en el parámetro `ahora_demo`; si está vacío se usa la hora real (vista v_ahora)."""
from datetime import datetime, timedelta

FORMATO = "%Y-%m-%dT%H:%M"


def ahora(con) -> datetime:
    return datetime.fromisoformat(con.execute("SELECT ahora FROM v_ahora").fetchone()[0])


def ahora_txt(con) -> str:
    return ahora(con).strftime(FORMATO)


def fijar(con, momento: datetime | str) -> None:
    valor = momento if isinstance(momento, str) else momento.strftime(FORMATO)
    con.execute("UPDATE parametro SET valor = ? WHERE clave = 'ahora_demo'", (valor,))
    con.commit()


def avanzar(con, horas: float) -> datetime:
    nuevo = ahora(con) + timedelta(hours=horas)
    fijar(con, nuevo)
    return nuevo


def a_fecha(valor) -> datetime | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(str(valor))


def horas_entre(desde, hasta) -> float | None:
    d, h = a_fecha(desde), a_fecha(hasta)
    if d is None or h is None:
        return None
    return (h - d).total_seconds() / 3600


def hace(desde, hasta) -> str:
    """Texto tipo 'hace 2 h 10 min' para mostrar la antigüedad de un dato."""
    horas = horas_entre(desde, hasta)
    if horas is None:
        return "nunca verificado"
    minutos = int(round(horas * 60))
    if minutos < 1:
        return "recién"
    if minutos < 60:
        return f"hace {minutos} min"
    h, m = divmod(minutos, 60)
    if h >= 48:
        return f"hace {h // 24} días"
    return f"hace {h} h {m} min" if m else f"hace {h} h"


def legible(valor) -> str:
    f = a_fecha(valor)
    return f.strftime("%d/%m %H:%M") if f else "—"
