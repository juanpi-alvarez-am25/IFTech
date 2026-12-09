"""Reporte del chofer: botones grandes o una frase, con foto opcional.
Sin señal queda en la cola del teléfono y se envía solo al reconectar."""
import streamlit as st

import comun
from dispositivo import sync
from nucleo import config, fotos, ia, reglas_l18, reloj
from nucleo.db import filas

u = comun.exigir("chofer")
c = comun.con()
e = comun.e
st.title("Reportar el camino")

if mensaje := st.session_state.pop("ultimo_resultado", None):
    st.success(mensaje)

tramos = {f"{f['nombre']}" + (f" ({f['ruta_vial']} km {f['km_inicio']:g}–{f['km_fin']:g})" if f["km_inicio"] is not None else ""): f["id_tramo"]
          for f in filas(c, "SELECT id_tramo, nombre, ruta_vial, km_inicio, km_fin FROM tramo ORDER BY id_tramo")}

if not comun.con_senal():
    st.markdown('<div class="aviso-sin-senal"><b>Sin señal.</b> Lo que cargues se guarda en el teléfono '
                'y se envía solo cuando vuelva la señal.</div>', unsafe_allow_html=True)

st.session_state.setdefault("n_foto", 0)


def enviar(datos: dict, archivo=None) -> bool:
    """El reporte siempre queda a nombre del chofer que inició sesión."""
    datos = {"chofer_id": u["chofer_id"], **datos}
    try:
        if archivo is not None:
            datos["foto"] = fotos.guardar(archivo.getvalue())
        if comun.con_senal():
            r = reglas_l18.registrar_reporte(c, **datos)
            comun.asegurar_publicado()
            st.session_state["ultimo_resultado"] = f"{r['mensaje']}  [{r['ref']}]"
        else:
            datos["fecha"] = reloj.ahora_txt(c)
            sync.encolar(c, "reporte", datos, u["id_usuario"])
            st.session_state["ultimo_resultado"] = "Guardado en el teléfono. Se envía al recuperar señal."
    except ValueError as error:
        st.error(str(error))
        return False
    st.session_state["n_foto"] += 1   # vacía el campo de foto para el próximo reporte
    return True


pestana_botones, pestana_frase = st.tabs(["Con botones", "Contalo en una frase"])

with pestana_botones:
    tramo = st.selectbox("Tramo", list(tramos))
    a, b = st.columns(2)
    km = a.number_input("Kilómetro (opcional)", min_value=0.0, step=1.0, value=None)
    comentario = b.text_input("Comentario (opcional)", max_chars=300)
    foto = st.file_uploader("Foto (opcional, PNG o JPG de hasta 5 MB)", type=["png", "jpg", "jpeg"],
                            key=f"foto_{st.session_state['n_foto']}")
    st.markdown("**¿Qué encontraste?**")
    tipos = list(config.TIPOS_EVENTO) + ["sin_novedad", "liberado"]
    columnas = st.columns(2)
    for i, tipo in enumerate(tipos):
        if columnas[i % 2].button(comun.nombre_tipo(tipo), key=f"btn_{tipo}", use_container_width=True,
                                  type="primary" if tipo == "sin_novedad" else "secondary"):
            if enviar({"tramo_id": tramos[tramo], "tipo": tipo, "km": km, "comentario": comentario or None}, foto):
                st.rerun()

with pestana_frase:
    st.caption("Ejemplo: “hay un piquete en la ruta 7 a la altura del km 9”. Se arma el reporte y vos lo confirmás.")
    frase = st.text_area("Qué pasa en el camino", max_chars=400)
    if st.button("Interpretar", disabled=not frase.strip()):
        st.session_state["propuesta"] = ia.interpretar_reporte(c, frase)
    if "propuesta" in st.session_state:
        prop, origen = st.session_state["propuesta"]
        nombre_tramo = next((k for k, v in tramos.items() if v == prop.tramo_id), None)
        valido = prop.tipo in tipos and prop.tramo_id in tramos.values()
        with st.container(border=True):
            st.markdown(f"**Entendí:** {comun.nombre_tipo(prop.tipo) if prop.tipo else '¿?'} en "
                        f"{nombre_tramo or 'tramo sin identificar'}" + (f", km {prop.km:g}" if prop.km else ""))
            st.caption(f"Interpretado por: {'IA' if origen == 'llm' else 'reglas (sin IA)'}")
            if valido:
                x, y = st.columns(2)
                if x.button("Confirmar y enviar", type="primary", use_container_width=True):
                    if enviar({"tramo_id": prop.tramo_id, "tipo": prop.tipo, "km": prop.km, "comentario": prop.comentario}):
                        st.session_state.pop("propuesta")
                        st.rerun()
                if y.button("Descartar", use_container_width=True):
                    st.session_state.pop("propuesta")
                    st.rerun()
            else:
                st.warning("No pude identificar el tipo o el tramo. Usá la pestaña de botones.")

cola = comun.cola()
if cola:
    st.subheader(f"Esperando señal ({len(cola)})")
    for item in cola:
        with st.container(border=True):
            st.markdown(f"Reporte cargado a las {reloj.legible(item['creado_en'])}"
                        + (f" — rechazado: {e(item['error'])}" if item["error"] else ""), unsafe_allow_html=True)
            if item["error"] and st.button("Descartar", key=f"descartar_{item['id_cola']}"):
                sync.descartar(c, item["id_cola"], u["id_usuario"])
                st.rerun()
    if comun.con_senal() and st.button("Reintentar envío", type="primary"):
        st.session_state["envios"] = sync.enviar(c, u["id_usuario"])
        comun.asegurar_publicado()
        st.rerun()

st.subheader("Últimos reportes del tramo elegido")
recientes = reglas_l18.reportes_recientes(c, tramos[tramo]) if comun.con_senal() else []
if not comun.con_senal():
    st.caption("Sin señal no se pueden consultar los reportes de otros choferes.")
elif not recientes:
    st.caption("Todavía no hay reportes de este tramo.")
for r in recientes:
    st.markdown(f"- {reloj.legible(r['creado_en'])} · {e(r['chofer'])} · {e(comun.nombre_tipo(r['tipo']))} · {e(r['estado'])} "
                f"<span class='ref'>[rep-{r['id_reporte']}]</span>", unsafe_allow_html=True)
    archivo = fotos.ruta(r["foto"])
    if archivo:
        with st.expander(f"Foto del reporte rep-{r['id_reporte']}"):
            st.image(str(archivo), use_container_width=True)
