"""Modelos Pydantic v2.

Dos usos:
1. Validar lo que entra desde la pantalla (ReporteEntrada) antes de tocar la base.
2. Validar la salida de la IA (salida estructurada). Si la IA devuelve algo que no
   cumple estos modelos, se reintenta una vez y después se usa el plan B (fallback).

Las listas cerradas son las mismas que los CHECK de nucleo/schema.sql.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TipoEvento = Literal["mal_estado", "corte", "viento", "lluvia", "nieve", "protesta"]
TipoReporte = Literal[
    "mal_estado", "corte", "viento", "lluvia", "nieve", "protesta",
    "sin_novedad", "liberado", "dano_unidad",
]
Componente = Literal[
    "frenos", "neumaticos", "luces", "hidraulica",
    "carroceria", "motor", "equipamiento_seguridad", "documentacion",
]


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------- Entrada desde la pantalla ----------------

class ReporteEntrada(_Estricto):
    chofer_id: int
    tramo_id: int
    tipo: TipoReporte
    km: float | None = Field(default=None, ge=0)
    comentario: str | None = Field(default=None, max_length=2000)
    unidad_id: int | None = None
    foto: str | None = None

    @model_validator(mode="after")
    def _dano_exige_unidad(self):
        if self.tipo == "dano_unidad" and self.unidad_id is None:
            raise ValueError("Un daño en la unidad tiene que indicar qué unidad")
        return self


# ---------------- Salidas de la IA ----------------

class EventoExtraido(_Estricto):
    """IA-1: un evento sacado de una noticia. La URL y la fecha NO las da la IA."""
    tramo_id: int | None = Field(description="id numérico del catálogo, o null si no se puede saber")
    km: float | None = None
    tipo: TipoEvento
    cita_textual: str = Field(min_length=5, description="frase literal copiada de la noticia")


class RespuestaExtractor(_Estricto):
    es_relevante: bool
    eventos: list[EventoExtraido] = Field(default_factory=list, max_length=5)


class Clasificacion(_Estricto):
    """IA-2: a qué componente se refiere un registro de taller/chofer/checklist."""
    componente: Componente | None
    naturaleza: Literal["falla", "mantenimiento"]
    resumen: str = Field(max_length=200)


class ReporteNatural(_Estricto):
    """IA-3: la frase del chofer convertida en un formulario precargado."""
    tramo_id: int | None = None
    tipo: TipoReporte | None = None
    km: float | None = Field(default=None, ge=0)
    comentario: str | None = None


class Briefing(_Estricto):
    """IA-4: tres líneas para el chofer, citando los ids de eventos entre corchetes."""
    lineas: list[str] = Field(min_length=1, max_length=3)
