"""Versiones publicadas del estado: qué recibió el dispositivo y cuándo (H13)."""
import json

import streamlit as st

import comun
from dispositivo import sync
from nucleo.db import filas

usuario = comun.exigir("logistica")
c = comun.con()
st.title("Versiones publicadas")
st.caption("Cada vez que algo cambia se publica una versión nueva. Si nada cambió, no se crea versión.")

versiones = filas(c, "SELECT version, generado, cant_eventos, substr(hash, 1, 10) AS hash FROM estado_version ORDER BY version DESC")
comun.tabla(versiones, {"version": "Versión", "generado": "Generado", "cant_eventos": "Eventos activos", "hash": "Huella"})

if len(versiones) >= 2:
    nums = [v["version"] for v in versiones]
    a, b = st.columns(2)
    desde = a.selectbox("Desde", nums, index=1)
    hasta = b.selectbox("Hasta", nums, index=0)
    leer = lambda n: json.loads(c.execute("SELECT contenido FROM estado_version WHERE version = ?", (n,)).fetchone()[0])
    d = sync.comparar(leer(desde), leer(hasta))
    st.markdown("**Diferencias**")
    for e in d["nuevos"]:
        st.markdown(f"- Nuevo: {comun.nombre_tipo(e['tipo'])} en {e['tramo']} [{e['ref']}]")
    for e in d["cerrados"]:
        st.markdown(f"- Cerrado: {comun.nombre_tipo(e['tipo'])} en {e['tramo']} [{e['ref']}]")
    for x in d["cambios_color"]:
        st.markdown(f"- {x['tramo']}: {x['antes']} → {x['despues']}")
    if not (d["nuevos"] or d["cerrados"] or d["cambios_color"]):
        st.caption("Sin diferencias de eventos ni colores (cambió otra cosa, por ejemplo una verificación).")

local = sync.leer_local(usuario["id_usuario"])
st.caption(f"Copia guardada en el dispositivo: versión {local['version'] if local else 'ninguna'}")
