"""Cosas que usan todas las pantallas: conexión, sesión y permisos, estilos (modo día y
modo noche), panel lateral, sincronización y mapa."""
import html
import sqlite3
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import folium  # noqa: E402
import streamlit as st  # noqa: E402

from dispositivo import sync  # noqa: E402
from nucleo import auth, config, db, llm, reloj  # noqa: E402
from servidor import publicar  # noqa: E402

COLOR_TEXTO = {"rojo": "Peligro confirmado", "amarillo": "Reporte sin confirmar",
               "verde": "Verificado, sin novedad", "gris": "Sin datos recientes"}
ROL_TEXTO = {"chofer": "Chofer", "logistica": "Logística"}

# Dos paletas: la de día es la del diseño original; la de noche baja el brillo para manejar de noche.
PALETAS = {
    "dia": {"fondo": "#F4F5F2", "lateral": "#E4E7E1", "tarjeta": "#FFFFFF", "borde": "#CDD2CA",
            "texto": "#1E2428", "secundario": "#5A6168", "acento": "#D98E04", "sobre_acento": "#1E2428",
            "campo": "#FFFFFF", "aviso": "#1E2428", "sobre_aviso": "#F4F5F2",
            "rojo": "#C62828", "amarillo": "#E0A800", "verde": "#2E7D32", "gris": "#7D858C"},
    "noche": {"fondo": "#0F1418", "lateral": "#151B20", "tarjeta": "#1A2127", "borde": "#2D3740",
              "texto": "#E8EDF2", "secundario": "#8E9CA8", "acento": "#F5A623", "sobre_acento": "#0F1418",
              "campo": "#111820", "aviso": "#2D3740", "sobre_aviso": "#E8EDF2",
              "rojo": "#EF5350", "amarillo": "#FFEE58", "verde": "#66BB6A", "gris": "#78909C"},
}
TEXTO_CHIP = {"dia": {"rojo": "#FFFFFF", "amarillo": "#1E2428", "verde": "#FFFFFF", "gris": "#FFFFFF"},
              "noche": {"rojo": "#0F1418", "amarillo": "#0F1418", "verde": "#0F1418", "gris": "#0F1418"}}

CSS_BASE = """
<style>
  .block-container {padding-top: 2.5rem; max-width: 1200px;}
  .estado {display:inline-block; padding:2px 10px; border-radius:4px; font-weight:600; font-size:0.85rem; white-space:nowrap;}
  .tarjeta {border:1px solid VAR_borde; border-radius:6px; padding:14px 16px; background:VAR_tarjeta; margin-bottom:10px; color:VAR_texto;}
  .tarjeta h4 {margin:0 0 6px 0; padding:0; font-size:1rem; color:VAR_texto;}
  .tarjeta p {margin:0; line-height:1.5; color:VAR_texto;}
  .tarjeta p.meta, .ref {font-size:0.85rem; color:VAR_secundario !important;}
  .tarjeta p.meta {margin-top:6px;}
  .ref {font-family:monospace; font-size:0.8rem;}
  .aviso-sin-senal {background:VAR_aviso; color:VAR_sobre_aviso; padding:10px 14px; border-radius:6px; margin-bottom:12px; border-left:4px solid VAR_acento;}
  .quien {border:1px solid VAR_borde; border-radius:6px; padding:10px 12px; background:VAR_tarjeta; margin-bottom:8px; color:VAR_texto;}
  .quien small {color:VAR_secundario;}
  table.tabla {width:100%; border-collapse:collapse; font-size:0.9rem; margin-bottom:1rem;}
  table.tabla th, table.tabla td {border-bottom:1px solid VAR_borde; padding:6px 8px; text-align:left; color:VAR_texto;}
  table.tabla th {color:VAR_secundario; font-weight:600;}
  div.stButton > button, div.stFormSubmitButton > button {min-height:3rem; font-weight:600;}
</style>
"""

CSS_NOCHE = """
<style>
  .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {background:VAR_fondo; color:VAR_texto;}
  [data-testid="stHeader"] {background:VAR_fondo;}
  [data-testid="stSidebar"], [data-testid="stSidebar"] > div {background:VAR_lateral;}
  .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp p, .stApp li, .stApp label, .stApp span,
  .stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"] {color:VAR_texto;}
  .stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p,
  .stApp small, .stApp .ref, .stApp .tarjeta p.meta {color:VAR_secundario !important;}
  .stApp a {color:VAR_acento;}
  .stApp hr {border-color:VAR_borde;}
  /* Campos */
  .stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="textarea"],
  .stApp [data-baseweb="select"] > div, .stApp input, .stApp textarea,
  .stApp [data-testid="stNumberInputContainer"], .stApp [data-testid="stFileUploaderDropzone"] {
    background:VAR_campo !important; color:VAR_texto !important; border-color:VAR_borde !important;}
  .stApp input::placeholder, .stApp textarea::placeholder {color:VAR_secundario !important; opacity:1;}
  .stApp [data-baseweb="select"] svg, .stApp [data-testid="stNumberInputContainer"] svg {fill:VAR_texto;}
  .stApp [data-baseweb="select"] div {background-color:VAR_campo !important; color:VAR_texto !important;}
  .stApp [data-testid="stNumberInputContainer"] button {background:VAR_tarjeta; color:VAR_texto;}
  /* Listas desplegables y calendario (se dibujan fuera de la app) */
  [data-baseweb="popover"] > div, [data-baseweb="popover"] [role="listbox"], [data-baseweb="popover"] ul,
  [data-baseweb="calendar"], [data-baseweb="calendar"] div {background:VAR_tarjeta !important; color:VAR_texto !important;}
  [data-baseweb="popover"] li, [data-baseweb="popover"] [role="option"], [data-baseweb="calendar"] button,
  [data-baseweb="popover"] [role="gridcell"] {color:VAR_texto !important;}
  [data-baseweb="popover"] li:hover, [data-baseweb="popover"] [aria-selected="true"] {background:VAR_borde !important;}
  /* Controles de la versión actual de Streamlit */
  .stApp [data-testid="stSelectbox"] [role="group"], .stApp [data-testid="stSelectbox"] input,
  .stApp [data-testid="stSelectbox"] button, .stApp [data-testid="stDateInput"] [role="group"],
  .stApp [data-testid="stDateInput"] button {background:VAR_campo !important; color:VAR_texto !important; border-color:VAR_borde !important;}
  .stApp [data-testid="stSelectbox"] svg, .stApp [data-testid="stDateInput"] svg {color:VAR_texto; fill:currentColor;}
  .stApp [data-testid="stDateInputField"] {background:VAR_campo !important; border-color:VAR_borde !important;}
  .stApp [data-testid="stDateInputField"] * {color:VAR_texto !important; background-color:transparent !important;}
  .stApp [data-testid="stTooltipIcon"] svg {color:VAR_secundario; stroke:VAR_secundario;}
  .stApp [data-testid="stVerticalBlock"], .stApp [data-testid="stHorizontalBlock"] {border-color:VAR_borde !important;}
  [data-testid="stSelectboxVirtualDropdown"], #stFloatingOverlayPortal [role="dialog"] {background:VAR_tarjeta !important; color:VAR_texto !important; border:1px solid VAR_borde;}
  [data-testid="stSelectboxVirtualDropdown"] [role="option"], #stFloatingOverlayPortal [role="dialog"] * {color:VAR_texto !important;}
  [data-testid="stSelectboxVirtualDropdown"] [role="option"][data-focused], [data-testid="stSelectboxVirtualDropdown"] [role="option"][data-hovered],
  [data-testid="stSelectboxVirtualDropdown"] [role="option"][data-selected] {background:VAR_borde !important;}
  #stFloatingOverlayPortal [role="dialog"] [data-selected] {background:VAR_acento !important; color:VAR_sobre_acento !important;}
  /* Botones */
  .stApp div.stButton > button, .stApp div.stFormSubmitButton > button, .stApp [data-testid="stBaseButton-secondary"] {
    background:VAR_tarjeta; color:VAR_texto; border:1px solid VAR_borde;}
  .stApp div.stButton > button:hover, .stApp div.stFormSubmitButton > button:hover {border-color:VAR_acento; color:VAR_acento;}
  .stApp button[kind="primary"], .stApp button[kind="primaryFormSubmit"] {
    background:VAR_acento !important; border-color:VAR_acento !important;}
  .stApp button[kind="primary"] *, .stApp button[kind="primaryFormSubmit"] * {color:VAR_sobre_acento !important;}
  .stApp button:disabled {opacity:0.5;}
  /* Contenedores */
  .stApp [data-testid="stVerticalBlockBorderWrapper"], .stApp [data-testid="stForm"],
  .stApp [data-testid="stExpander"] details {border-color:VAR_borde !important; background:transparent;}
  .stApp [data-testid="stExpander"] details {border:1px solid VAR_borde !important;}
  .stApp [data-testid="stExpander"] summary:hover {color:VAR_acento;}
  .stApp [data-baseweb="tab-list"] {border-bottom-color:VAR_borde;}
  .stApp [data-baseweb="tab"] {background:transparent;}
  .stApp [data-baseweb="tab"][aria-selected="true"] p {color:VAR_acento;}
  .stApp [data-baseweb="tab-highlight"] {background:VAR_acento;}
  .stApp [data-testid="stAlertContainer"] {background:VAR_tarjeta; border:1px solid VAR_borde;}
  .stApp [data-testid="stAlertContainer"] * {color:VAR_texto !important;}
  .stApp [data-testid="stSidebarNav"] a span, .stApp [data-testid="stSidebarNavLink"] span {color:VAR_texto;}
  .stApp [data-testid="stSidebarNavLink"][aria-current="page"] {background:VAR_borde;}
  .stApp [data-testid="stFileUploaderDropzone"] * {color:VAR_texto;}
  .stApp iframe {border-radius:6px;}
</style>
"""


# ---------------- Conexión, sesión y permisos ----------------

def con() -> sqlite3.Connection:
    """Una conexión por sesión de navegador: dos pestañas nunca comparten transacción."""
    if "_con" not in st.session_state:
        st.session_state["_con"] = db.asegurar()
    return st.session_state["_con"]


def e(texto) -> str:
    """Escapa texto escrito por personas antes de ponerlo dentro de HTML."""
    return html.escape("" if texto is None else str(texto))


def usuario() -> dict | None:
    return st.session_state.get("usuario")


def iniciar_sesion(u: dict) -> None:
    token = auth.abrir_sesion(con(), u["id_usuario"])
    noche = bool(st.session_state.get("modo_noche") or u["modo_noche"])   # respeta lo elegido en la pantalla de ingreso
    if noche != bool(u["modo_noche"]):
        auth.guardar_modo_noche(con(), u["id_usuario"], noche)
        u = {**u, "modo_noche": int(noche)}
    st.session_state.update(usuario=u, token=token, modo_noche=noche, con_senal=True)
    st.query_params["s"] = token


def restaurar_sesion() -> dict | None:
    """Valida la sesión en cada pantalla: si logística dio de baja al usuario o le cambió
    la contraseña, deja de tener acceso en el momento. Al recargar la página se recupera
    la sesión con el token de la dirección."""
    token = st.session_state.get("token") or st.query_params.get("s")
    actual = auth.usuario_de_sesion(con(), token)
    if actual is None:
        for clave in ("usuario", "token"):
            st.session_state.pop(clave, None)
        if "s" in st.query_params:
            del st.query_params["s"]
        return None
    if "usuario" not in st.session_state:
        st.session_state["modo_noche"] = bool(actual["modo_noche"])
    st.session_state.update(usuario=actual, token=token)
    st.query_params["s"] = token
    return actual


def cerrar_sesion() -> None:
    auth.cerrar_sesion(con(), st.session_state.get("token"))
    conexion = st.session_state.get("_con")
    st.session_state.clear()
    st.session_state["_con"] = conexion
    st.query_params.clear()


def exigir(rol: str) -> dict:
    """Primera línea de cada pantalla restringida. El menú ya oculta lo que no corresponde,
    pero el permiso se comprueba igual, acá y dentro de cada operación."""
    u = usuario()
    if u is None or u["rol"] != rol:
        st.error("Esta pantalla es solo para " + ROL_TEXTO[rol].lower() + ".")
        st.stop()
    return u


def con_senal() -> bool:
    return st.session_state.get("con_senal", True)


def requiere_senal(accion: str = "hacer cambios") -> bool:
    if con_senal():
        return True
    st.markdown(f'<div class="aviso-sin-senal"><b>Sin señal.</b> Para {e(accion)} necesitás recuperar la señal.</div>',
                unsafe_allow_html=True)
    return False


# ---------------- Estilos ----------------

def modo() -> str:
    return "noche" if st.session_state.get("modo_noche") else "dia"


def color(nombre: str) -> str:
    return PALETAS[modo()][nombre]


def estilos() -> None:
    paleta = PALETAS[modo()]
    css = CSS_BASE + (CSS_NOCHE if modo() == "noche" else "")
    for clave in sorted(paleta, key=len, reverse=True):
        css = css.replace(f"VAR_{clave}", paleta[clave])
    st.markdown(css, unsafe_allow_html=True)


def chip(nombre_color: str, texto: str | None = None) -> str:
    return (f'<span class="estado" style="background:{color(nombre_color)};color:{TEXTO_CHIP[modo()][nombre_color]}">'
            f'{e(texto or nombre_color.upper())}</span>')


def tabla(filas: list[dict], columnas: dict[str, str]) -> None:
    """Tabla simple que respeta el modo noche. columnas: {clave: título}."""
    cabecera = "".join(f"<th>{e(t)}</th>" for t in columnas.values())
    cuerpo = "".join("<tr>" + "".join(f"<td>{e('—' if f.get(k) is None else f[k])}</td>" for k in columnas) + "</tr>" for f in filas)
    st.markdown(f"<table class='tabla'><thead><tr>{cabecera}</tr></thead><tbody>{cuerpo}</tbody></table>", unsafe_allow_html=True)


def _guardar_modo_noche() -> None:
    if usuario():
        auth.guardar_modo_noche(con(), usuario()["id_usuario"], bool(st.session_state.get("modo_noche")))


def interruptor_noche() -> None:
    st.toggle("🌙 Modo noche", key="modo_noche", on_change=_guardar_modo_noche,
              help="Fondo oscuro para usar de noche. Lo podés cambiar cuando quieras.")


# ---------------- Sincronización ----------------

def asegurar_publicado():
    """Cada cambio en la base se publica; si nada cambió no se crea versión nueva."""
    try:
        return publicar.publicar(con())
    except sqlite3.IntegrityError:   # otra pestaña publicó la misma versión en el mismo instante
        con().rollback()
        return None


def cola() -> list[dict]:
    return sync.pendientes(con(), usuario()["id_usuario"])


def sincronizar() -> None:
    """Con señal: primero sube lo que quedó en cola, después publica y baja la versión nueva."""
    if not con_senal():
        return
    c, uid = con(), usuario()["id_usuario"]
    viejo = sync.leer_local(uid)
    enviados = sync.enviar(c, uid, reintentar_errores=False)
    asegurar_publicado()
    nuevo = sync.descargar(uid)
    if enviados:
        st.session_state["envios"] = enviados
    if st.session_state.pop("al_reconectar", False) or enviados:
        st.session_state["cambios"] = sync.comparar(viejo, nuevo)


def avisos() -> None:
    """Qué se envió y qué cambió al recuperar la señal. Se muestra una sola vez."""
    for r in st.session_state.pop("envios", []):
        (st.success if r["ok"] else st.error)(("Enviado al recuperar señal: " if r["ok"] else "No se pudo enviar: ") + r["mensaje"])
    cambios = st.session_state.pop("cambios", None)
    if cambios and (cambios["nuevos"] or cambios["cerrados"] or cambios["cambios_color"]):
        with st.container(border=True):
            st.markdown(f"**Qué cambió mientras no tenías señal** (versión {cambios['desde']} → {cambios['hasta']})")
            for ev in cambios["nuevos"]:
                st.markdown(f"- Nuevo: {e(nombre_tipo(ev['tipo']))} en {e(ev['tramo'])} <span class='ref'>[{e(ev['ref'])}]</span>",
                            unsafe_allow_html=True)
            for ev in cambios["cerrados"]:
                st.markdown(f"- Ya no está: {e(nombre_tipo(ev['tipo']))} en {e(ev['tramo'])}", unsafe_allow_html=True)
            for x in cambios["cambios_color"]:
                st.markdown(f"- {e(x['tramo'])}: {x['antes'] or '—'} → {x['despues']}", unsafe_allow_html=True)


def estado_para_mostrar() -> tuple[dict | None, bool]:
    """Devuelve (estado, es_copia_local). Siempre se muestra la copia del dispositivo, con los
    colores recalculados a la hora actual y los reportes propios que siguen en cola."""
    c = con()
    local = sync.leer_local(usuario()["id_usuario"])
    if local is None:
        return None, not con_senal()
    return sync.aplicar_antiguedad(local, reloj.ahora(c), db.param(c, "umbral_gris_horas"), cola()), not con_senal()


# ---------------- Panel lateral ----------------

def _cambiar_senal() -> None:
    if st.session_state.get("con_senal"):
        st.session_state["al_reconectar"] = True


def panel_lateral() -> None:
    c, u = con(), usuario()
    st.session_state.setdefault("con_senal", True)
    with st.sidebar:
        st.markdown(f"<div class='quien'><b>{e(u['nombre'])}</b><br><small>{ROL_TEXTO[u['rol']]} · usuario {e(u['usuario'])}</small></div>",
                    unsafe_allow_html=True)
        interruptor_noche()
        st.toggle("Dispositivo con señal", key="con_senal", on_change=_cambiar_senal,
                  help="Apagalo para simular una zona sin cobertura: lo que cargues queda en cola.")
        pendientes = len(cola())
        if pendientes:
            st.warning(f"{pendientes} carga(s) esperando señal")
        with st.expander("Control de demo"):
            st.caption(f"Hora de la demo: **{reloj.legible(reloj.ahora(c))}**")
            columnas = st.columns(3)
            for columna, horas in zip(columnas, (1, 12, 30)):
                if columna.button(f"+{horas} h", key=f"avanzar_{horas}", use_container_width=True):
                    reloj.avanzar(c, horas)
                    st.rerun()
            st.caption(f"IA: {llm.descripcion()}")
            if u["rol"] == "logistica":
                seguro = st.checkbox("Borrar todo y volver a los datos de demo")
                if st.button("Reiniciar datos de demo", use_container_width=True, disabled=not seguro):
                    db.reiniciar_en_sitio(c)
                    cerrar_sesion()
                    st.rerun()
        if st.button("Cerrar sesión", use_container_width=True):
            cerrar_sesion()
            st.rerun()


# ---------------- Mapa ----------------

def mapa(estado: dict, resaltar: list[int] | None = None, extra: list[tuple[float, float]] | None = None) -> folium.Map:
    """extra: puntos (lat, lon) de un tramo que se está por crear, para previsualizarlo."""
    m = folium.Map(location=[-38.32, -68.82], zoom_start=11, control_scale=True, tiles="OpenStreetMap")
    if modo() == "noche":   # mismo mapa base, oscurecido: no depende de otro proveedor de mapas
        m.get_root().header.add_child(folium.Element(
            "<style>.leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(0.85) contrast(0.9);}"
            ".leaflet-container{background:#0F1418;}</style>"))
    todos = []
    for t in estado["tramos"]:
        if not t.get("geometria"):
            continue
        puntos = [(lat, lon) for lon, lat in t["geometria"]["coordinates"]]
        todos += puntos
        folium.PolyLine(puntos, color=color(t["color"]), weight=9 if resaltar and t["id_tramo"] in resaltar else 6,
                        opacity=0.9, tooltip=f"{t['nombre']} — {COLOR_TEXTO[t['color']]}").add_to(m)
    for r in estado["rutas"]:
        if r["lat"] is not None and r["lon"] is not None:
            todos.append((r["lat"], r["lon"]))
            folium.Marker([r["lat"], r["lon"]], tooltip=r["locacion"], icon=folium.Icon(color="darkblue", icon="flag")).add_to(m)
    if extra:
        todos += extra
        folium.PolyLine(extra, color=color("acento"), weight=7, dash_array="8", tooltip="Tramo nuevo (sin guardar)").add_to(m)
        for punto, nombre in ((extra[0], "Inicio"), (extra[-1], "Fin")):
            folium.CircleMarker(punto, radius=6, color=color("acento"), fill=True, tooltip=nombre).add_to(m)
    if todos:
        m.fit_bounds([[min(p[0] for p in todos), min(p[1] for p in todos)], [max(p[0] for p in todos), max(p[1] for p in todos)]],
                     padding=(20, 20))
    return m


def nombre_tipo(tipo: str) -> str:
    return config.ETIQUETA_TIPO.get(tipo, tipo)
