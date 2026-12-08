"""Punto de entrada:  streamlit run app/inicio.py"""
import comun  # noqa: F401  (agrega la raíz del proyecto al path)
import streamlit as st

st.set_page_config(page_title="Ruta Lista", layout="wide")

paginas = {
    "Chofer": [
        st.Page("pantallas/chofer.py", title="Antes de salir", default=True),
        st.Page("pantallas/reportar.py", title="Reportar el camino"),
    ],
    "Base": [
        st.Page("pantallas/flota.py", title="Flota y checklist"),
        st.Page("pantallas/validar.py", title="Validar noticias"),
        st.Page("pantallas/historial.py", title="Versiones publicadas"),
    ],
}

nav = st.navigation(paginas)
comun.estilos()
comun.panel_demo()
nav.run()
