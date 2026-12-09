"""Tramos: alta de tramos de ruta con su trazo en el mapa, y de locaciones. Solo logística."""
import streamlit as st
from streamlit_folium import st_folium

import comun
from nucleo import config, gestion
from nucleo.db import filas

usuario = comun.exigir("logistica")
c = comun.con()
st.title("Tramos")
if aviso := st.session_state.pop("tramo_aviso", None):
    st.success(aviso)

puede = comun.requiere_senal("cargar tramos")
estado, _ = comun.estado_para_mostrar()
locaciones = {f["nombre"]: f for f in filas(c, "SELECT * FROM locacion ORDER BY nombre")}

st.subheader("Nuevo tramo")
st.caption("Cargá dónde empieza y dónde termina (latitud y longitud, por ejemplo copiadas de un mapa). "
           "El trazo se dibuja solo y lo ves antes de guardar.")
n = st.session_state.setdefault("n_tramo", 0)   # cambia después de guardar para vaciar el formulario
a, b = st.columns(2)
nombre = a.text_input("Nombre del tramo", max_chars=80, placeholder="RP7 km 25-30", key=f"t_nombre_{n}")
locacion = b.selectbox("Locación a la que lleva", list(locaciones), key=f"t_locacion_{n}")
ruta_vial = a.text_input("Ruta o camino (opcional)", max_chars=40, placeholder="RP7", key=f"t_ruta_{n}")
superficie = b.selectbox("Superficie", config.SUPERFICIES, format_func=str.capitalize, key=f"t_sup_{n}")
km_inicio = a.number_input("Km inicial (opcional)", min_value=0.0, step=1.0, value=None, key=f"t_km1_{n}")
km_fin = b.number_input("Km final (opcional)", min_value=0.0, step=1.0, value=None, key=f"t_km2_{n}")

p1, p2, p3, p4 = st.columns(4)
lat1 = p1.number_input("Inicio: latitud", value=None, format="%.5f", min_value=-90.0, max_value=90.0, key=f"t_lat1_{n}")
lon1 = p2.number_input("Inicio: longitud", value=None, format="%.5f", min_value=-180.0, max_value=180.0, key=f"t_lon1_{n}")
lat2 = p3.number_input("Fin: latitud", value=None, format="%.5f", min_value=-90.0, max_value=90.0, key=f"t_lat2_{n}")
lon2 = p4.number_input("Fin: longitud", value=None, format="%.5f", min_value=-180.0, max_value=180.0, key=f"t_lon2_{n}")
with st.expander("Punto intermedio (opcional, para una curva)"):
    q1, q2 = st.columns(2)
    lat_m = q1.number_input("Latitud intermedia", value=None, format="%.5f", min_value=-90.0, max_value=90.0, key=f"t_latm_{n}")
    lon_m = q2.number_input("Longitud intermedia", value=None, format="%.5f", min_value=-180.0, max_value=180.0, key=f"t_lonm_{n}")
intermedios = [(lat_m, lon_m)] if lat_m is not None and lon_m is not None else []

rutas = {f["nombre"]: f["id_ruta"] for f in filas(c, "SELECT id_ruta, nombre FROM ruta WHERE locacion_id = ? ORDER BY nombre",
                                                    (locaciones[locacion]["id_locacion"],))} if locaciones else {}
SIN_RUTA, RUTA_NUEVA = "No sumarlo a ninguna ruta todavía", "Crear una ruta nueva con este tramo"
destino = st.selectbox("¿En qué ruta se usa?", [SIN_RUTA, *[f"Sumarlo al final de: {r}" for r in rutas], RUTA_NUEVA], key=f"t_destino_{n}",
                       help="Un tramo que no está en ninguna ruta se ve en el mapa y se puede reportar, pero no entra en la ruta recomendada.")
nueva_ruta = None
if destino == RUTA_NUEVA:
    r1, r2 = st.columns(2)
    nueva_ruta = {"nombre": r1.text_input("Nombre de la ruta nueva", max_chars=80, key=f"t_rn_{n}"),
                  "tiempo_base_min": r2.number_input("Minutos de viaje sin novedades", min_value=1, max_value=1440, value=60, key=f"t_rm_{n}")}
ruta_id = next((i for r, i in rutas.items() if destino == f"Sumarlo al final de: {r}"), None)

completos = None not in (lat1, lon1, lat2, lon2)
if completos and estado:
    st.markdown("**Vista previa**")
    st_folium(comun.mapa(estado, extra=[(lat1, lon1), *intermedios, (lat2, lon2)]), height=380,
              use_container_width=True, returned_objects=[], key=f"previa_{comun.modo()}")

if st.button("Guardar tramo", type="primary", disabled=not (puede and locaciones)):
    try:
        gestion.crear_tramo(c, usuario["id_usuario"], nombre, locaciones[locacion]["id_locacion"], superficie,
                            (lat1, lon1), (lat2, lon2), intermedios, ruta_vial, km_inicio, km_fin, ruta_id, nueva_ruta)
    except (ValueError, PermissionError) as error:
        st.error(str(error))
    else:
        st.session_state["tramo_aviso"] = f"Tramo «{nombre.strip()}» cargado. Los choferes ya lo ven en el mapa (en gris hasta el primer reporte)."
        st.session_state["n_tramo"] += 1
        st.rerun()

with st.expander("Nueva locación"):
    with st.form("nueva_locacion", clear_on_submit=True):
        x, y = st.columns(2)
        nombre_loc = x.text_input("Nombre de la locación", max_chars=80)
        yacimiento = y.text_input("Yacimiento (opcional)", max_chars=80)
        lat_loc = x.number_input("Latitud", value=None, format="%.5f", min_value=-90.0, max_value=90.0)
        lon_loc = y.number_input("Longitud", value=None, format="%.5f", min_value=-180.0, max_value=180.0)
        crear_loc = st.form_submit_button("Guardar locación", disabled=not puede)
    if crear_loc:
        try:
            gestion.crear_locacion(c, usuario["id_usuario"], nombre_loc, yacimiento, lat_loc, lon_loc)
        except (ValueError, PermissionError) as error:
            st.error(str(error))
        else:
            st.session_state["tramo_aviso"] = f"Locación «{nombre_loc.strip()}» cargada."
            st.rerun()

st.subheader("Tramos cargados")
tramos = gestion.listar_tramos(c)
for t in tramos:
    t["km"] = f"{t['km_inicio']:g}–{t['km_fin']:g}" if t["km_inicio"] is not None else None
comun.tabla(tramos, {"nombre": "Tramo", "locacion": "Locación", "ruta_vial": "Ruta", "km": "Km",
                     "superficie": "Superficie", "rutas": "Se usa en"})
