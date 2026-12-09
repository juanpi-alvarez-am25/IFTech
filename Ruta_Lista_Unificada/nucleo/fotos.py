"""Fotos de evidencia: PNG o JPG de hasta 5 MB. Se guardan en datos/fotos con un nombre
al azar y en la base queda solo la ruta relativa."""
import uuid
from pathlib import Path

from . import config

FIRMAS = {b"\x89PNG\r\n\x1a\n": ".png", b"\xff\xd8\xff": ".jpg"}


def guardar(contenido: bytes) -> str:
    if not contenido:
        raise ValueError("La foto está vacía.")
    if len(contenido) > config.FOTO_MAX_BYTES:
        raise ValueError("La foto supera los 5 MB.")
    extension = next((ext for firma, ext in FIRMAS.items() if contenido.startswith(firma)), None)
    if extension is None:  # se mira el contenido, no el nombre del archivo
        raise ValueError("La foto tiene que ser PNG o JPG.")
    carpeta = Path(config.DIR_FOTOS)
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"{uuid.uuid4().hex}{extension}"
    (carpeta / nombre).write_bytes(contenido)
    return f"fotos/{nombre}"


def ruta(relativa: str | None) -> Path | None:
    """Devuelve el archivo si existe y está dentro de la carpeta de fotos."""
    if not relativa:
        return None
    archivo = Path(config.DIR_FOTOS) / Path(relativa).name
    return archivo if archivo.is_file() else None
