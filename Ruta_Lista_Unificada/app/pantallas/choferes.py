"""Choferes y usuarios: alta de choferes, usuario y contraseña inicial, bajas. Solo logística."""
from datetime import date

import streamlit as st

import comun
from nucleo import auth, gestion

usuario = comun.exigir("logistica")
c = comun.con()
e = comun.e
st.title("Choferes y usuarios")

if aviso := st.session_state.pop("chofer_aviso", None):
    st.success(aviso)
if credencial := st.session_state.pop("credencial", None):
    st.warning(f"Anotá estos datos y pasáselos al chofer: **no se vuelven a mostrar**.\n\n"
               f"Usuario: `{credencial[0]}` · Contraseña inicial: `{credencial[1]}`\n\n"
               "La primera vez que entre se le va a pedir que elija su propia contraseña.")

puede = comun.requiere_senal("administrar choferes")
hoy = comun.reloj.ahora(c).date()
AYUDA_CLAVE = "Dejala vacía para generar una al azar."

with st.expander("Nuevo chofer"):
    with st.form("nuevo_chofer"):
        a, b = st.columns(2)
        nombre = a.text_input("Nombre y apellido", max_chars=80)
        legajo = b.text_input("Legajo (opcional)", max_chars=20)
        licencia = a.date_input("Vencimiento de la licencia (opcional)", value=None, max_value=date(hoy.year + 20, 12, 31), format="DD/MM/YYYY")
        st.markdown("**Acceso a la aplicación**")
        x, y = st.columns(2)
        nombre_usuario = x.text_input("Usuario (opcional)", max_chars=30, placeholder="jperez",
                                      help="Si lo dejás vacío se crea el chofer sin acceso; se lo podés dar después.")
        clave = y.text_input("Contraseña inicial", max_chars=128, help=AYUDA_CLAVE)
        crear = st.form_submit_button("Guardar chofer", type="primary", disabled=not puede)
    if crear:
        try:
            clave_final = (clave or auth.generar_clave()) if nombre_usuario.strip() else None
            gestion.crear_chofer(c, usuario["id_usuario"], nombre, legajo, licencia,
                                 usuario=nombre_usuario.strip() or None, clave=clave_final)
        except (ValueError, PermissionError) as error:
            st.error(str(error))
        else:
            st.session_state["chofer_aviso"] = f"Chofer {nombre.strip()} cargado."
            if clave_final:
                st.session_state["credencial"] = (auth.normalizar_usuario(nombre_usuario), clave_final)
            st.rerun()

choferes = gestion.listar_choferes(c)
st.subheader(f"Choferes ({len(choferes)})")
for ch in choferes:
    with st.container(border=True):
        chips = [comun.chip("verde", "Activo") if ch["activo"] else comun.chip("gris", "Dado de baja")]
        if ch["vence_licencia"]:
            vence = date.fromisoformat(ch["vence_licencia"])
            if vence < hoy:
                chips.append(comun.chip("rojo", "Licencia vencida"))
            elif (vence - hoy).days <= 30:
                chips.append(comun.chip("amarillo", "Licencia por vencer"))
        acceso = (f"usuario {e(ch['usuario'])}" + (" (todavía no eligió su contraseña)" if ch["debe_cambiar_clave"] else "")
                  if ch["usuario"] else "sin usuario")
        licencia_txt = (f"licencia hasta el {date.fromisoformat(ch['vence_licencia']):%d/%m/%Y}"
                        if ch["vence_licencia"] else "licencia sin cargar")
        st.markdown(f"**{e(ch['nombre'])}** &nbsp;{' '.join(chips)}<br><span class='ref'>Legajo {e(ch['legajo'] or '—')} · "
                    f"{licencia_txt} · acceso: {acceso}</span>", unsafe_allow_html=True)
        with st.expander("Administrar"):
            if ch["usuario"] is None:
                with st.form(f"usuario_{ch['id_chofer']}"):
                    x, y = st.columns(2)
                    nuevo_usuario = x.text_input("Usuario", max_chars=30)
                    nueva_clave = y.text_input("Contraseña inicial", max_chars=128, help=AYUDA_CLAVE)
                    dar = st.form_submit_button("Crear usuario", type="primary", disabled=not (puede and ch["activo"]))
                if dar:
                    try:
                        clave_final = nueva_clave or auth.generar_clave()
                        gestion.crear_usuario_de_chofer(c, usuario["id_usuario"], ch["id_chofer"], nuevo_usuario, clave_final)
                    except (ValueError, PermissionError) as error:
                        st.error(str(error))
                    else:
                        st.session_state["credencial"] = (auth.normalizar_usuario(nuevo_usuario), clave_final)
                        st.rerun()
            else:
                with st.form(f"clave_{ch['id_chofer']}"):
                    nueva_clave = st.text_input("Contraseña nueva", max_chars=128, help=AYUDA_CLAVE)
                    cambiar = st.form_submit_button("Restablecer contraseña", disabled=not puede)
                if cambiar:
                    try:
                        clave_final = nueva_clave or auth.generar_clave()
                        auth.restablecer_clave(c, usuario["id_usuario"], ch["id_usuario"], clave_final)
                    except (ValueError, PermissionError) as error:
                        st.error(str(error))
                    else:
                        st.session_state["credencial"] = (ch["usuario"], clave_final)
                        st.rerun()
            with st.form(f"editar_{ch['id_chofer']}"):
                x, y = st.columns(2)
                nombre_nuevo = x.text_input("Nombre y apellido", value=ch["nombre"], max_chars=80)
                legajo_nuevo = y.text_input("Legajo", value=ch["legajo"] or "", max_chars=20)
                licencia_nueva = st.date_input("Vencimiento de la licencia", format="DD/MM/YYYY", max_value=date(hoy.year + 20, 12, 31),
                                               value=date.fromisoformat(ch["vence_licencia"]) if ch["vence_licencia"] else None)
                guardar = st.form_submit_button("Guardar datos", disabled=not puede)
            if guardar:
                try:
                    gestion.editar_chofer(c, usuario["id_usuario"], ch["id_chofer"], nombre_nuevo, legajo_nuevo, licencia_nueva)
                except (ValueError, PermissionError) as error:
                    st.error(str(error))
                else:
                    st.session_state["chofer_aviso"] = f"Datos de {nombre_nuevo.strip()} actualizados."
                    st.rerun()
            texto = "Dar de baja" if ch["activo"] else "Reactivar"
            if st.button(texto, key=f"activar_{ch['id_chofer']}", disabled=not puede,
                         help="La baja bloquea el ingreso y cierra su sesión; el historial se conserva."):
                gestion.activar_chofer(c, usuario["id_usuario"], ch["id_chofer"], not ch["activo"])
                st.session_state["chofer_aviso"] = f"{ch['nombre']}: {'reactivado' if not ch['activo'] else 'dado de baja'}."
                st.rerun()
