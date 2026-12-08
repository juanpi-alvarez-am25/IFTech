"""Cosas que usan todas las pantallas: conexión, panel de demo, colores y mapa."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import folium  # noqa: E402
import streamlit as st  # noqa: E402

from dispositivo import sync  # noqa: E402
from nucleo import config, db, llm, reloj  # noqa: E402
from servidor import publicar  # noqa: E402

COLOR_HEX = {"rojo": "#C62828", "amarillo": "#E0A800", "verde": "#2E7D32", "gris": "#7D858C"}
COLOR_TEXTO = {"rojo": "Peligro confirmado", "amarillo": "Reporte sin confirmar",
               "verde": "Verificado, sin novedad", "gris": "Sin datos recientes"}

CSS = """
<style>
  .block-container {padding-top: 2rem; max-width: 1200px;}
  .estado {display:inline-block; padding:2px 10px; border-radius:4px; font-weight:600; font-size:0.85rem; color:#fff;}
  .tarjeta {border:1px solid #CDD2CA; border-radius:6px; padding:14px 16px; background:#FFFFFF; margin-bottom:10px;}
  .tarjeta h4 {margin:0 0 6px 0; font-size:1rem;}
  .tarjeta p {margin:0; line-height:1.5;}
  .aviso-sin-senal {background:#1E2428; color:#F4F5F2; padding:10px 14px; border-radius:6px; margin-bottom:12px;}
  .ref {font-family:monospace; font-size:0.8rem; color:#5A6168;}
  .tarjeta p.meta {font-size:0.85rem; color:#5A6168; margin-top:6px;}
  div.stButton > button {min-height:3rem; font-weight:600;}
</style>
"""


@st.cache_resource
def _conexion():
    return db.asegurar()


def con():
    return _conexion()


def estilos():
    st.markdown(CSS, unsafe_allow_html=True)


def chip(color: str, texto: str | None = None) -> str:
    return f'<span class="estado" style="background:{COLOR_HEX[color]}">{texto or color.upper()}</span>'


def asegurar_publicado():
    """Cada cambio en la base se publica; si nada cambió no se crea versión nueva."""
    return publicar.publicar(con())


def con_senal() -> bool:
    return st.session_state.get("con_senal", True)


def panel_demo():
    """Barra lateral: reloj de demo, señal on/off, IA y reinicio. Lo usa el que presenta."""
    c = con()
    st.session_state.setdefault("con_senal", True)
    st.session_state.setdefault("cola_ids", [])
    with st.sidebar:
        st.markdown("### Control de demo")
        st.caption(f"Hora de la demo: **{reloj.legible(reloj.ahora(c))}**")
        a, b = st.columns(2)
        if a.button("+1 h", use_container_width=True):
            reloj.avanzar(c, 1); st.rerun()
        if b.button("+12 h", use_container_width=True):
            reloj.avanzar(c, 12); st.rerun()

        senal = st.toggle("Dispositivo con señal", value=st.session_state["con_senal"],
                          help="Apagalo para simular que el chofer está en una zona sin cobertura.")
        if senal != st.session_state["con_senal"]:
            st.session_state["con_senal"] = senal
            if senal:
                st.session_state["al_reconectar"] = True
            st.rerun()

        pend = len(sync.pendientes(c, st.session_state["cola_ids"]))
        if pend:
            st.warning(f"{pend} carga(s) esperando señal")

        st.divider()
        st.caption(f"IA: {llm.descripcion()}")
        if st.button("Reiniciar datos de demo", use_container_width=True):
            _conexion.clear()
            db.reiniciar()
            for k in ("cola_ids", "version_vista", "al_reconectar", "cambios"):
                st.session_state.pop(k, None)
            st.rerun()


def estado_para_mostrar() -> tuple[dict | None, bool]:
    """Devuelve (estado, es_copia_local). Con señal publica, descarga y usa lo último;
    sin señal usa la copia local y le aplica la antigüedad (verde viejo -> gris)."""
    c = con()
    umbral = db.param(c, "umbral_gris_horas")
    if con_senal():
        asegurar_publicado()
        viejo = sync.leer_local()
        nuevo = sync.descargar()
        if st.session_state.pop("al_reconectar", False):
            st.session_state["cambios"] = sync.comparar(viejo, nuevo)
        return (sync.aplicar_antiguedad(nuevo, reloj.ahora(c), umbral) if nuevo else None), False
    local = sync.leer_local()
    return (sync.aplicar_antiguedad(local, reloj.ahora(c), umbral) if local else None), True


def mapa(estado: dict, resaltar: list[int] | None = None) -> folium.Map:
    m = folium.Map(location=[-38.32, -68.82], zoom_start=11, tiles="OpenStreetMap", control_scale=True)
    for t in estado["tramos"]:
        if not t.get("geometria"):
            continue
        puntos = [(lat, lon) for lon, lat in t["geometria"]["coordinates"]]
        grosor = 9 if resaltar and t["id_tramo"] in resaltar else 6
        folium.PolyLine(
            puntos, color=COLOR_HEX[t["color"]], weight=grosor, opacity=0.9,
            tooltip=f"{t['nombre']} — {COLOR_TEXTO[t['color']]}",
        ).add_to(m)
    for r in estado["rutas"]:
        folium.Marker([r["lat"], r["lon"]], tooltip=r["locacion"],
                      icon=folium.Icon(color="darkblue", icon="flag")).add_to(m)
    return m


def nombre_tipo(tipo: str) -> str:
    return config.ETIQUETA_TIPO.get(tipo, tipo)
