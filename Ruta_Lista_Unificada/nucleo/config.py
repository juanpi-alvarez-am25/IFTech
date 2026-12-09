"""Configuración general. Los umbrales numéricos (vigencias, puntos, penalizaciones)
NO viven acá: están en la tabla `parametro` de la base (ficha técnica, H8 y H10),
así se pueden cambiar desde la base sin tocar código."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv es opcional
    load_dotenv = None

RAIZ = Path(__file__).resolve().parent.parent
if load_dotenv:
    load_dotenv(RAIZ / ".env")


def _ruta(variable: str, por_defecto: Path) -> Path:
    valor = os.getenv(variable)
    if not valor:
        return por_defecto
    ruta = Path(valor)
    return ruta if ruta.is_absolute() else RAIZ / ruta


RUTA_DB = _ruta("RUTA_DB", RAIZ / "datos" / "ruta_lista.db")
DIR_SALIDA = RAIZ / "servidor" / "salida"
DIR_PROMPTS = RAIZ / "servidor" / "prompts"
DIR_CACHE_DISPOSITIVO = RAIZ / "dispositivo" / "cache"
DIR_FOTOS = RAIZ / "datos" / "fotos"
CACHE_LLM = RAIZ / "datos" / "cache_llm.json"
NOTICIAS_CSV = RAIZ / "datos" / "noticias.csv"

LLM_PROVEEDOR = os.getenv("LLM_PROVEEDOR", "ninguno").strip().lower()
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODELO = os.getenv("LLM_MODELO", "").strip()
MODELO_POR_DEFECTO = {"gemini": "gemini-2.5-flash", "groq": "llama-3.3-70b-versatile"}
MODO_DEMO = os.getenv("MODO_DEMO", "true").strip().lower() == "true"

VERSION_CONTRATO = "ficha-v1"

# ---------------- Listas cerradas (iguales a los CHECK de schema.sql) ----------------
TIPOS_EVENTO = ("mal_estado", "corte", "viento", "lluvia", "nieve", "protesta")
TIPOS_SIN_EVENTO = ("sin_novedad", "liberado", "dano_unidad")
TIPOS_REPORTE = TIPOS_EVENTO + TIPOS_SIN_EVENTO
TIPOS_BLOQUEAN = ("corte", "protesta")
ESTADOS_ACTIVOS = ("pendiente", "confirmado", "posiblemente_liberado")

COMPONENTES = (
    "frenos", "neumaticos", "luces", "hidraulica",
    "carroceria", "motor", "equipamiento_seguridad", "documentacion",
)

ETIQUETA_TIPO = {
    "mal_estado": "Tramo en mal estado / bache",
    "corte": "Corte",
    "viento": "Viento",
    "lluvia": "Lluvia",
    "nieve": "Nieve",
    "protesta": "Protesta",
    "sin_novedad": "Sin novedad / tramo OK",
    "liberado": "Liberado / reparado",
    "dano_unidad": "Daño en la unidad",
}

ETIQUETA_COMPONENTE = {
    "frenos": "Frenos",
    "neumaticos": "Neumáticos",
    "luces": "Luces",
    "hidraulica": "Hidráulica",
    "carroceria": "Carrocería",
    "motor": "Motor",
    "equipamiento_seguridad": "Equipamiento de seguridad",
    "documentacion": "Documentación",
}

# Ítems del checklist según la ficha (columna -> etiqueta, componente, crítico)
ITEMS_CHECKLIST = {
    "tiene_gato": ("Gato", "equipamiento_seguridad"),
    "tiene_rueda_aux": ("Rueda de auxilio", "equipamiento_seguridad"),
    "tiene_botiquin": ("Botiquín", "equipamiento_seguridad"),
    "tiene_matafuego": ("Matafuego", "equipamiento_seguridad"),
    "docs_ok": ("Documentación", "documentacion"),
    "frenos_ok": ("Frenos", "frenos"),
    "luces_ok": ("Luces", "luces"),
    "neumaticos_ok": ("Neumáticos", "neumaticos"),
    "cinturones_ok": ("Cinturones de seguridad", "equipamiento_seguridad"),
    "fluidos_ok": ("Niveles de fluidos (aceite, agua)", "motor"),
}
# Ítems cuyo fallo impide la salida de la unidad (supuesto a confirmar con los mentores).
ITEMS_BLOQUEAN = ("frenos_ok", "luces_ok", "neumaticos_ok")
# Ítems de estado mecánico: se describen como "falla", no como "falta".
ITEMS_DE_ESTADO = ("frenos_ok", "luces_ok", "neumaticos_ok", "cinturones_ok", "fluidos_ok")
TIPOS_DOCUMENTO = {"rto": "RTO", "seguro": "Seguro", "habilitacion": "Habilitación", "otro": "Otro"}
SUPERFICIES = ("asfalto", "ripio", "tierra")
FOTO_MAX_BYTES = 5 * 1024 * 1024


def clase_de(tipo: str) -> str:
    """H2: mal_estado es estructural, el resto coyuntural."""
    return "estructural" if tipo == "mal_estado" else "coyuntural"
