"""Usuarios, contraseñas y sesiones.

- Dos roles: 'chofer' (ve el mapa y reporta el camino) y 'logistica' (administra todo).
- La contraseña nunca se guarda: se guarda PBKDF2-HMAC-SHA256 con sal propia por usuario.
- Cinco intentos fallidos seguidos bloquean el usuario unos minutos.
- La sesión es un token al azar; en la base queda solo su hash.
- Los permisos se comprueban acá (exigir_rol), no solo escondiendo pantallas.

Las sesiones y los bloqueos usan la hora real, no el reloj de la demo: adelantar la
demo 30 horas no tiene que cerrar la sesión de nadie.
"""
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from .db import fila

ROLES = ("chofer", "logistica")
ITERACIONES = 240_000
LARGO_MINIMO = 8
MAX_INTENTOS = 5
BLOQUEO_MINUTOS = 5
SESION_HORAS = 12
PATRON_USUARIO = re.compile(r"^[a-z0-9._-]{3,30}$")
MENSAJE_GENERICO = "Usuario o contraseña incorrectos."

# Usuarios de la demo. Son credenciales de ejemplo, públicas a propósito: cambiarlas antes de un uso real.
USUARIOS_DEMO = (
    ("logistica", "Logistica2026", "logistica", 5),
    ("chofer1", "Chofer2026a", "chofer", 1),
    ("chofer2", "Chofer2026b", "chofer", 2),
)


class ErrorAcceso(Exception):
    """El ingreso no se pudo hacer; el mensaje se puede mostrar tal cual."""


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _derivar(clave: str, sal: bytes, iteraciones: int) -> str:
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, iteraciones).hex()


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def normalizar_usuario(usuario: str) -> str:
    usuario = (usuario or "").strip().lower()
    if not PATRON_USUARIO.match(usuario):
        raise ValueError("El usuario debe tener entre 3 y 30 caracteres: letras, números, punto, guion o guion bajo.")
    return usuario


def validar_clave(clave: str) -> None:
    clave = clave or ""
    if len(clave) < LARGO_MINIMO:
        raise ValueError(f"La contraseña debe tener al menos {LARGO_MINIMO} caracteres.")
    if len(clave) > 128:
        raise ValueError("La contraseña es demasiado larga.")
    if not re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]", clave) or not re.search(r"\d", clave):
        raise ValueError("La contraseña debe combinar letras y números.")


def generar_clave() -> str:
    """Contraseña inicial fácil de dictar: 10 caracteres sin los que se confunden (0/O, 1/l)."""
    letras, numeros = "abcdefghjkmnpqrstuvwxyz", "23456789"
    clave = [secrets.choice(letras) for _ in range(7)] + [secrets.choice(numeros) for _ in range(3)]
    secrets.SystemRandom().shuffle(clave)
    return "".join(clave)


def _publico(u: dict) -> dict:
    """Lo que guarda la pantalla de un usuario: nunca el hash ni la sal."""
    return {k: u[k] for k in ("id_usuario", "usuario", "rol", "chofer_id", "nombre", "debe_cambiar_clave", "modo_noche")}


def _buscar(con, donde: str, valor) -> dict | None:
    return fila(con, f"""SELECT u.*, c.nombre FROM usuario u JOIN chofer c ON c.id_chofer = u.chofer_id
                         WHERE {donde}""", (valor,))


def obtener(con, usuario_id: int) -> dict | None:
    u = _buscar(con, "u.id_usuario = ? AND u.activo = 1", usuario_id)
    return _publico(u) if u else None


def exigir_rol(con, usuario_id: int | None, rol: str) -> dict:
    """Corta la operación si quien la pide no tiene ese rol o está dado de baja."""
    u = obtener(con, usuario_id) if usuario_id is not None else None
    if u is None or u["rol"] != rol:
        raise PermissionError("No tenés permiso para hacer esto.")
    return u


def crear_usuario(con, usuario: str, clave: str, rol: str, chofer_id: int, creado_por: int | None = None,
                  debe_cambiar: bool = True, confirmar: bool = True) -> int:
    usuario = normalizar_usuario(usuario)
    validar_clave(clave)
    if rol not in ROLES:
        raise ValueError("Rol inválido.")
    if fila(con, "SELECT 1 FROM chofer WHERE id_chofer = ?", (chofer_id,)) is None:
        raise ValueError("La persona no existe.")
    if fila(con, "SELECT 1 FROM usuario WHERE usuario = ?", (usuario,)):
        raise ValueError(f"El usuario «{usuario}» ya existe.")
    if fila(con, "SELECT 1 FROM usuario WHERE chofer_id = ?", (chofer_id,)):
        raise ValueError("Esa persona ya tiene un usuario.")
    sal = secrets.token_bytes(16)
    cur = con.execute(
        """INSERT INTO usuario (usuario, rol, chofer_id, clave_hash, clave_sal, iteraciones,
                                debe_cambiar_clave, creado_en, creado_por)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (usuario, rol, chofer_id, _derivar(clave, sal, ITERACIONES), sal.hex(), ITERACIONES,
         1 if debe_cambiar else 0, _ahora().isoformat(), creado_por))
    if confirmar:
        con.commit()
    return cur.lastrowid


def _guardar_clave(con, usuario_id: int, clave: str, debe_cambiar: bool) -> None:
    sal = secrets.token_bytes(16)
    con.execute("""UPDATE usuario SET clave_hash = ?, clave_sal = ?, iteraciones = ?, debe_cambiar_clave = ?,
                          intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id_usuario = ?""",
                (_derivar(clave, sal, ITERACIONES), sal.hex(), ITERACIONES, 1 if debe_cambiar else 0, usuario_id))


def autenticar(con, usuario: str, clave: str) -> dict:
    """Devuelve el usuario si la contraseña es correcta; si no, levanta ErrorAcceso.
    El mensaje es el mismo para usuario inexistente y contraseña mala, para no revelar cuáles existen."""
    nombre = (usuario or "").strip().lower()
    u = _buscar(con, "u.usuario = ?", nombre)
    if u is None:
        _derivar(clave or "", b"sal-de-relleno-16", ITERACIONES)  # mismo trabajo que un usuario real
        raise ErrorAcceso(MENSAJE_GENERICO)
    ahora = _ahora()
    if u["bloqueado_hasta"] and datetime.fromisoformat(u["bloqueado_hasta"]) > ahora:
        raise ErrorAcceso(f"Demasiados intentos fallidos. Probá de nuevo en {BLOQUEO_MINUTOS} minutos.")
    correcta = hmac.compare_digest(_derivar(clave or "", bytes.fromhex(u["clave_sal"]), u["iteraciones"]), u["clave_hash"])
    if not correcta:
        intentos = u["intentos_fallidos"] + 1
        hasta = (ahora + timedelta(minutes=BLOQUEO_MINUTOS)).isoformat() if intentos >= MAX_INTENTOS else None
        con.execute("UPDATE usuario SET intentos_fallidos = ?, bloqueado_hasta = ? WHERE id_usuario = ?",
                    (0 if hasta else intentos, hasta, u["id_usuario"]))
        con.commit()
        raise ErrorAcceso(MENSAJE_GENERICO)
    if not u["activo"]:
        raise ErrorAcceso("Este usuario está dado de baja. Hablá con logística.")
    con.execute("UPDATE usuario SET intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id_usuario = ?", (u["id_usuario"],))
    con.commit()
    return _publico(u)


def abrir_sesion(con, usuario_id: int) -> str:
    token = secrets.token_urlsafe(32)
    ahora = _ahora()
    con.execute("DELETE FROM sesion WHERE vence_en <= ?", (ahora.isoformat(),))
    con.execute("INSERT INTO sesion (token_hash, usuario_id, creada_en, vence_en) VALUES (?, ?, ?, ?)",
                (_hash_token(token), usuario_id, ahora.isoformat(), (ahora + timedelta(hours=SESION_HORAS)).isoformat()))
    con.commit()
    return token


def usuario_de_sesion(con, token: str | None) -> dict | None:
    if not token:
        return None
    s = fila(con, "SELECT usuario_id FROM sesion WHERE token_hash = ? AND vence_en > ?",
             (_hash_token(token), _ahora().isoformat()))
    return obtener(con, s["usuario_id"]) if s else None


def cerrar_sesion(con, token: str | None) -> None:
    if token:
        con.execute("DELETE FROM sesion WHERE token_hash = ?", (_hash_token(token),))
        con.commit()


def cerrar_sesiones_de(con, usuario_id: int) -> None:
    con.execute("DELETE FROM sesion WHERE usuario_id = ?", (usuario_id,))


def cambiar_clave(con, usuario_id: int, actual: str, nueva: str) -> None:
    """El propio usuario cambia su contraseña: tiene que saber la actual."""
    u = _buscar(con, "u.id_usuario = ?", usuario_id)
    if u is None or not u["activo"]:
        raise PermissionError("No tenés permiso para hacer esto.")
    if not hmac.compare_digest(_derivar(actual or "", bytes.fromhex(u["clave_sal"]), u["iteraciones"]), u["clave_hash"]):
        raise ValueError("La contraseña actual no es correcta.")
    validar_clave(nueva)
    if nueva == actual:
        raise ValueError("La contraseña nueva tiene que ser distinta de la actual.")
    _guardar_clave(con, usuario_id, nueva, debe_cambiar=False)
    con.commit()


def restablecer_clave(con, actor_id: int, usuario_id: int, nueva: str) -> None:
    """Logística le pone una contraseña nueva a un chofer. Se le pedirá cambiarla al entrar."""
    exigir_rol(con, actor_id, "logistica")
    validar_clave(nueva)
    if fila(con, "SELECT 1 FROM usuario WHERE id_usuario = ?", (usuario_id,)) is None:
        raise ValueError("El usuario no existe.")
    _guardar_clave(con, usuario_id, nueva, debe_cambiar=True)
    cerrar_sesiones_de(con, usuario_id)
    con.execute("INSERT INTO auditoria (usuario_id, accion, detalle, fecha) VALUES (?, 'restablecer_clave', ?, ?)",
                (actor_id, f"usuario {usuario_id}", _ahora().isoformat()))
    con.commit()


def guardar_modo_noche(con, usuario_id: int, activo: bool) -> None:
    con.execute("UPDATE usuario SET modo_noche = ? WHERE id_usuario = ?", (1 if activo else 0, usuario_id))
    con.commit()


def sembrar_demo(con) -> None:
    for usuario, clave, rol, chofer_id in USUARIOS_DEMO:
        if fila(con, "SELECT 1 FROM chofer WHERE id_chofer = ?", (chofer_id,)) and \
                not fila(con, "SELECT 1 FROM usuario WHERE usuario = ?", (usuario,)):
            crear_usuario(con, usuario, clave, rol, chofer_id, debe_cambiar=False, confirmar=False)
    con.commit()
