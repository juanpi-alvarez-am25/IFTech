"""Punto de entrada:  streamlit run app/inicio.py

Sin sesión solo existe la pantalla de ingreso. Con sesión, el menú se arma según el rol:
el chofer ve el mapa y el reporte del camino; logística ve y administra todo lo demás.
"""
import comun  # noqa: F401  (agrega la raíz del proyecto al path)
import streamlit as st

st.set_page_config(page_title="Ruta Lista", layout="wide")

usuario = comun.restaurar_sesion()
cuenta = st.Page("pantallas/cuenta.py", title="Mi cuenta")

if usuario is None:
    nav = st.navigation([st.Page("pantallas/login.py", title="Ingresar")], position="hidden")
    comun.estilos()
    nav.run()
    st.stop()

if usuario["debe_cambiar_clave"]:
    paginas = [cuenta]          # hasta que no elija su contraseña no entra a nada más
elif usuario["rol"] == "chofer":
    paginas = {
        "Mi viaje": [
            st.Page("pantallas/chofer.py", title="Mapa y estado de tramos", default=True),
            st.Page("pantallas/reportar.py", title="Reportar el camino"),
        ],
        "Cuenta": [cuenta],
    }
else:
    paginas = {
        "Operación": [
            st.Page("pantallas/chofer.py", title="Mapa y estado de tramos", default=True),
            st.Page("pantallas/validar.py", title="Validar noticias"),
            st.Page("pantallas/historial.py", title="Versiones publicadas"),
        ],
        "Flota": [
            st.Page("pantallas/flota.py", title="Revisión antes de salir"),
            st.Page("pantallas/unidades.py", title="Unidades"),
        ],
        "Administración": [
            st.Page("pantallas/choferes.py", title="Choferes y usuarios"),
            st.Page("pantallas/tramos.py", title="Tramos"),
        ],
        "Cuenta": [cuenta],
    }

nav = st.navigation(paginas)
comun.estilos()
comun.sincronizar()      # antes del panel: así la cola ya figura enviada
comun.panel_lateral()
comun.avisos()
nav.run()
