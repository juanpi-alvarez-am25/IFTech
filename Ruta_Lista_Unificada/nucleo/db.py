"""Acceso a SQLite. Uso por consola:

    python -m nucleo.db --semillas    # crea la base con los datos de demo si no existe
    python -m nucleo.db --reiniciar   # borra todo y vuelve a cargar la demo
"""
import argparse
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from . import config

AQUI = Path(__file__).resolve().parent
ESQUEMA = AQUI / "schema.sql"
SEMILLAS = AQUI / "semillas.sql"


def conectar(ruta=None) -> sqlite3.Connection:
    ruta = str(ruta or config.RUTA_DB)
    con = sqlite3.connect(ruta, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    if ruta != ":memory:":
        con.execute("PRAGMA journal_mode = WAL")  # varias pestañas leen y escriben a la vez
    return con


def inicializar(con: sqlite3.Connection, semillas: bool = True) -> None:
    con.executescript(ESQUEMA.read_text(encoding="utf-8"))
    if semillas:
        con.executescript(SEMILLAS.read_text(encoding="utf-8"))
        from . import auth  # acá para evitar el import circular
        auth.sembrar_demo(con)
    con.commit()


@contextmanager
def atomico(con: sqlite3.Connection, nombre: str = "operacion"):
    """Varias escrituras que entran todas o ninguna (SAVEPOINT). No hace commit:
    quien llama decide cuándo confirmar, así se puede sumar el recibo de sincronización."""
    con.execute(f"SAVEPOINT {nombre}")
    try:
        yield
    except BaseException:
        con.execute(f"ROLLBACK TO SAVEPOINT {nombre}")
        con.execute(f"RELEASE SAVEPOINT {nombre}")
        raise
    else:
        con.execute(f"RELEASE SAVEPOINT {nombre}")


def reiniciar_en_sitio(con: sqlite3.Connection) -> None:
    """Vuelve a los datos de demo sin borrar el archivo (en Windows no se puede borrar
    una base que otra pestaña tiene abierta). Las demás sesiones quedan deslogueadas."""
    con.commit()
    con.execute("PRAGMA foreign_keys = OFF")
    for tipo in ("view", "trigger", "table"):
        for (nombre,) in con.execute("SELECT name FROM sqlite_master WHERE type = ? AND name NOT LIKE 'sqlite_%'", (tipo,)).fetchall():
            con.execute(f'DROP {tipo.upper()} IF EXISTS "{nombre}"')
    con.commit()
    con.execute("PRAGMA foreign_keys = ON")
    _borrar_generados()
    inicializar(con)


def _borrar_generados() -> None:
    for carpeta in (config.DIR_SALIDA, config.DIR_CACHE_DISPOSITIVO):
        carpeta.mkdir(parents=True, exist_ok=True)
        for archivo in carpeta.glob("*.json"):
            archivo.unlink()
    if config.DIR_FOTOS.exists():
        for archivo in config.DIR_FOTOS.iterdir():
            if archivo.suffix.lower() in (".png", ".jpg"):
                archivo.unlink()


def reiniciar(ruta=None) -> sqlite3.Connection:
    ruta = Path(ruta or config.RUTA_DB)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    for sufijo in ("", "-wal", "-shm"):
        Path(str(ruta) + sufijo).unlink(missing_ok=True)
    _borrar_generados()
    con = conectar(ruta)
    inicializar(con)
    return con


def asegurar(ruta=None) -> sqlite3.Connection:
    """Devuelve una conexión; si la base no existe la crea con la demo."""
    ruta = Path(ruta or config.RUTA_DB)
    if not ruta.exists():
        return reiniciar(ruta)
    return conectar(ruta)


def filas(con, sql: str, params=()) -> list[dict]:
    return [dict(f) for f in con.execute(sql, params).fetchall()]


def fila(con, sql: str, params=()) -> dict | None:
    f = con.execute(sql, params).fetchone()
    return dict(f) if f else None


def param(con, clave: str, tipo=float):
    f = con.execute("SELECT valor FROM parametro WHERE clave = ?", (clave,)).fetchone()
    if f is None:
        raise KeyError(f"Falta el parámetro {clave}")
    return tipo(f[0])


def fijar_param(con, clave: str, valor) -> None:
    con.execute("UPDATE parametro SET valor = ? WHERE clave = ?", (str(valor), clave))
    con.commit()


def siguiente_id_evento(con) -> str:
    """Los eventos de noticias usan id de texto 'ev-NNN' (ficha). Nunca se reutilizan."""
    numeros = [int(f[0][3:]) for f in con.execute("SELECT id_evento FROM evento_fuente") if f[0][3:].isdigit()]
    return f"ev-{(max(numeros, default=0) + 1):03d}"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Base de datos de Ruta Lista")
    p.add_argument("--semillas", action="store_true", help="crear la base con la demo si no existe")
    p.add_argument("--reiniciar", action="store_true", help="borrar y volver a cargar la demo")
    a = p.parse_args()
    if a.reiniciar:
        reiniciar()
        print(f"Base reiniciada en {config.RUTA_DB}")
    else:
        asegurar()
        print(f"Base lista en {config.RUTA_DB}")
