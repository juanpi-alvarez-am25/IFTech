"""Unidades: alta de vehículos por patente, kilometraje y baja. Solo logística."""
from datetime import date

import streamlit as st

import comun
from nucleo import config, gestion

usuario = comun.exigir("logistica")
c = comun.con()
e = comun.e
st.title("Unidades")
if aviso := st.session_state.pop("unidad_aviso", None):
    st.success(aviso)

unidades = gestion.listar_unidades(c)
puede = comun.requiere_senal("cargar o modificar unidades")

with st.expander("Nueva unidad", expanded=not unidades):
    hoy = comun.reloj.ahora(c).date()
    with st.form("nueva_unidad"):
        a, b = st.columns(2)
        patente = a.text_input("Patente", max_chars=9, placeholder="AB123CD")
        marca = b.text_input("Marca y modelo", max_chars=60, placeholder="Scania R450")
        km_actual = a.number_input("Kilometraje actual", min_value=0, step=1000, value=0)
        km_servicio = b.number_input("Kilometraje del último servicio", min_value=0, step=1000, value=0)
        vence_rto = a.date_input("Vencimiento de la RTO (opcional)", value=None, max_value=date(hoy.year + 20, 12, 31), format="DD/MM/YYYY")
        vence_seguro = b.date_input("Vencimiento del seguro (opcional)", value=None, max_value=date(hoy.year + 20, 12, 31), format="DD/MM/YYYY")
        crear = st.form_submit_button("Guardar unidad", type="primary", disabled=not puede)
    if crear:
        try:
            gestion.crear_unidad(c, usuario["id_usuario"], patente, marca, km_actual, km_servicio,
                                 {"rto": vence_rto, "seguro": vence_seguro})
        except (ValueError, PermissionError) as error:
            st.error(str(error))
        else:
            st.session_state["unidad_aviso"] = f"Unidad {gestion.normalizar_patente(patente)} cargada."
            st.rerun()

st.subheader(f"Unidades cargadas ({len(unidades)})")
for un in unidades:
    with st.container(border=True):
        estado = comun.chip("verde", "Activa") if un["activa"] else comun.chip("gris", "Dada de baja")
        st.markdown(f"**{e(un['patente'])}** · {e(un['marca_modelo'] or 'Sin modelo')} &nbsp;{estado}<br>"
                    f"<span class='ref'>{un['km_actual']:,} km · último servicio a los {un['km_ultimo_servicio']:,} km</span>".replace(",", "."),
                    unsafe_allow_html=True)
        with st.expander("Modificar"):
            with st.form(f"editar_unidad_{un['id_unidad']}"):
                marca_nueva = st.text_input("Marca y modelo", value=un["marca_modelo"] or "", max_chars=60)
                x, y = st.columns(2)
                km_nuevo = x.number_input("Kilometraje actual", min_value=0, step=1000, value=un["km_actual"])
                servicio_nuevo = y.number_input("Kilometraje del último servicio", min_value=0, step=1000, value=un["km_ultimo_servicio"])
                guardar = st.form_submit_button("Guardar cambios", disabled=not puede)
            if guardar:
                try:
                    gestion.actualizar_unidad(c, usuario["id_usuario"], un["id_unidad"], marca_nueva, km_nuevo, servicio_nuevo)
                except (ValueError, PermissionError) as error:
                    st.error(str(error))
                else:
                    st.session_state["unidad_aviso"] = f"Unidad {un['patente']} actualizada."
                    st.rerun()
            texto = "Dar de baja" if un["activa"] else "Reactivar"
            if st.button(texto, key=f"activar_unidad_{un['id_unidad']}", disabled=not puede):
                gestion.activar_unidad(c, usuario["id_usuario"], un["id_unidad"], not un["activa"])
                st.session_state["unidad_aviso"] = f"Unidad {un['patente']}: {'reactivada' if not un['activa'] else 'dada de baja'}."
                st.rerun()
st.caption("Los vencimientos, el checklist y las fallas de cada unidad se cargan en Revisión antes de salir. "
           f"Documentos admitidos: {', '.join(config.TIPOS_DOCUMENTO.values())}.")
