"""Ingreso con usuario y contraseña. Según el rol se abre la vista de chofer o la de logística."""
import streamlit as st

import comun
from nucleo import auth, config

c = comun.con()
_, centro, _ = st.columns([1, 1.3, 1])
with centro:
    st.title("Ruta Lista")
    st.caption("Estado de los tramos y revisión de unidades · Vaca Muerta")
    with st.form("ingreso"):
        nombre = st.text_input("Usuario", max_chars=30, autocomplete="username")
        clave = st.text_input("Contraseña", type="password", max_chars=128, autocomplete="current-password")
        entrar = st.form_submit_button("Ingresar", type="primary", use_container_width=True)
    if entrar:
        if not nombre.strip() or not clave:
            st.error("Completá usuario y contraseña.")
        else:
            try:
                comun.iniciar_sesion(auth.autenticar(c, nombre, clave))
            except auth.ErrorAcceso as error:
                st.error(str(error))
            else:
                st.rerun()
    comun.interruptor_noche()
    if config.MODO_DEMO:
        with st.expander("Usuarios de la demo"):
            st.caption("Credenciales de ejemplo, solo para la demostración.")
            comun.tabla([{"rol": comun.ROL_TEXTO[rol], "usuario": usuario, "clave": clave_demo}
                         for usuario, clave_demo, rol, _ in auth.USUARIOS_DEMO],
                        {"rol": "Rol", "usuario": "Usuario", "clave": "Contraseña"})
