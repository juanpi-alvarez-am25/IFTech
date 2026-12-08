"""Cliente único de IA: `completar_json(prompt, esquema)`.

- Proveedores: Gemini o Groq (variable LLM_PROVEEDOR). Cambiar de proveedor toca solo este archivo.
- Temperatura 0 y salida JSON validada con Pydantic. Si no valida, reintenta una vez.
- Caché por hash de la entrada en datos/cache_llm.json: una entrada ya procesada no
  vuelve a llamar a la API, así la demo corre sin internet.
- Sin clave o sin red lanza LLMNoDisponible y quien llama usa el plan B (fallback.py).
Usa solo la librería estándar (urllib) para no sumar dependencias.
"""
import hashlib
import json
import threading
import urllib.error
import urllib.request

from pydantic import BaseModel, ValidationError

from . import config

_candado = threading.Lock()


class LLMNoDisponible(Exception):
    """No hay clave, no hay red o el proveedor no respondió."""


class LLMRespuestaInvalida(Exception):
    """La IA respondió dos veces algo que no cumple el esquema."""


def proveedor() -> str:
    return config.LLM_PROVEEDOR if config.LLM_PROVEEDOR in ("gemini", "groq") else "ninguno"


def modelo() -> str:
    return config.LLM_MODELO or config.MODELO_POR_DEFECTO.get(proveedor(), "")


def disponible() -> bool:
    return proveedor() != "ninguno" and bool(config.LLM_API_KEY)


def descripcion() -> str:
    if disponible():
        return f"IA activa: {proveedor()} ({modelo()})"
    return "IA sin clave: se usa la caché y las reglas del plan B"


def _clave(prompt: str, esquema: type[BaseModel]) -> str:
    return hashlib.sha256(f"{esquema.__name__}\n{prompt}".encode()).hexdigest()


def _leer_cache() -> dict:
    try:
        return json.loads(config.CACHE_LLM.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _guardar_cache(clave: str, valor: dict) -> None:
    with _candado:
        cache = _leer_cache()
        cache[clave] = valor
        config.CACHE_LLM.parent.mkdir(parents=True, exist_ok=True)
        config.CACHE_LLM.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def _post(url: str, cuerpo: dict, encabezados: dict) -> dict:
    pedido = urllib.request.Request(
        url, data=json.dumps(cuerpo).encode(), method="POST",
        headers={"Content-Type": "application/json", **encabezados},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=25) as r:
            return json.loads(r.read().decode())
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise LLMNoDisponible(f"{proveedor()}: {e}") from e


def _llamar(prompt: str) -> str:
    if proveedor() == "gemini":
        datos = _post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{modelo()}:generateContent",
            {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}},
            {"x-goog-api-key": config.LLM_API_KEY},
        )
        return datos["candidates"][0]["content"]["parts"][0]["text"]
    datos = _post(
        "https://api.groq.com/openai/v1/chat/completions",
        {"model": modelo(), "temperature": 0, "response_format": {"type": "json_object"},
         "messages": [{"role": "user", "content": prompt}]},
        {"Authorization": f"Bearer {config.LLM_API_KEY}"},
    )
    return datos["choices"][0]["message"]["content"]


def _limpiar(texto: str) -> str:
    texto = texto.strip()
    if texto.startswith("```"):
        texto = texto.strip("`")
        texto = texto[texto.find("{"):]
    return texto


def completar_json(prompt: str, esquema: type[BaseModel]) -> BaseModel:
    clave = _clave(prompt, esquema)
    guardado = _leer_cache().get(clave)
    if guardado is not None:
        return esquema.model_validate(guardado)
    if not disponible():
        raise LLMNoDisponible("Sin proveedor o sin clave de API")

    instruccion = (
        f"{prompt}\n\nRespondé SOLO con un objeto JSON que cumpla este JSON Schema:\n"
        f"{json.dumps(esquema.model_json_schema(), ensure_ascii=False)}"
    )
    error = None
    for _ in range(2):  # un intento + un reintento
        try:
            objeto = esquema.model_validate(json.loads(_limpiar(_llamar(instruccion))))
            _guardar_cache(clave, objeto.model_dump())
            return objeto
        except (json.JSONDecodeError, ValidationError, KeyError, IndexError) as e:
            error = e
    raise LLMRespuestaInvalida(str(error))
