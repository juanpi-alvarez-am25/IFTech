"""Mi cuenta: datos del usuario y cambio de contraseña."""
import streamlit as st

import comun
from nucleo import auth

c = comun.con()
u = comun.usuario()
st.title("Mi cuenta")

if mensaje := st.session_state.pop("clave_cambiada", None):
    st.success(mensaje)
if u["debe_cambiar_clave"]:
    st.warning("Logística te dio una contraseña inicial. Elegí una propia para empezar a usar la aplicación.")
    if st.button("Cerrar sesión"):
        comun.cerrar_sesion()
        st.rerun()

st.markdown(f"<div class='tarjeta'><h4>{comun.e(u['nombre'])}</h4><p>Usuario: {comun.e(u['usuario'])} · "
            f"Rol: {comun.ROL_TEXTO[u['rol']]}</p></div>", unsafe_allow_html=True)

st.subheader("Cambiar contraseña")
with st.form("cambiar_clave", clear_on_submit=True):
    actual = st.text_input("Contraseña actual", type="password", max_chars=128)
    nueva = st.text_input("Contraseña nueva", type="password", max_chars=128,
                          help=f"Al menos {auth.LARGO_MINIMO} caracteres, con letras y números.")
    repetida = st.text_input("Repetí la contraseña nueva", type="password", max_chars=128)
    guardar = st.form_submit_button("Guardar contraseña", type="primary")
if guardar:
    if nueva != repetida:
        st.error("Las dos contraseñas nuevas no coinciden.")
    else:
        try:
            auth.cambiar_clave(c, u["id_usuario"], actual, nueva)
        except (ValueError, PermissionError) as error:
            st.error(str(error))
        else:
            st.session_state["clave_cambiada"] = "Contraseña actualizada."
            st.rerun()
