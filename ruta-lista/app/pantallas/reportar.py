"""Reporte del chofer: botones grandes o una frase. Sin señal queda en cola."""
import streamlit as st

import comun
from dispositivo import sync
from nucleo import config, ia
from nucleo.db import filas
from nucleo import reglas_l18

c = comun.con()
st.title("Reportar el camino")

choferes = {f["nombre"]: f["id_chofer"] for f in filas(c, "SELECT id_chofer, nombre FROM chofer WHERE rol = 'chofer'")}
tramos = {f"{f['nombre']} ({f['ruta_vial']} km {f['km_inicio']:g}–{f['km_fin']:g})": f["id_tramo"]
          for f in filas(c, "SELECT id_tramo, nombre, ruta_vial, km_inicio, km_fin FROM tramo ORDER BY id_tramo")}
unidades = {f["patente"]: f["id_unidad"] for f in filas(c, "SELECT id_unidad, patente FROM unidad")}

a, b = st.columns(2)
chofer = a.selectbox("Quién reporta", list(choferes))
unidad = b.selectbox("Unidad", list(unidades))

if not comun.con_senal():
    st.markdown('<div class="aviso-sin-senal"><b>Sin señal.</b> Lo que cargues se guarda en el teléfono '
                'y se envía solo cuando vuelva la señal.</div>', unsafe_allow_html=True)


def enviar(datos: dict):
    datos = {"chofer_id": choferes[chofer], "unidad_id": unidades[unidad], **datos}
    if comun.con_senal():
        r = reglas_l18.registrar_reporte(c, **datos)
        comun.asegurar_publicado()
        st.session_state["ultimo_resultado"] = (True, r["mensaje"], r["ref"])
    else:
        datos["fecha"] = comun.reloj.ahora_txt(c)
        st.session_state["cola_ids"].append(sync.encolar(c, "reporte", datos))
        st.session_state["ultimo_resultado"] = (True, "Guardado en el teléfono. Se envía al recuperar señal.", "cola")


pestana_botones, pestana_frase = st.tabs(["Con botones", "Contalo en una frase (IA)"])

with pestana_botones:
    tramo = st.selectbox("Tramo", list(tramos))
    km = st.number_input("Kilómetro (opcional)", min_value=0.0, step=1.0, value=None)
    comentario = st.text_input("Comentario (opcional)", max_chars=300)
    st.markdown("**¿Qué encontraste?**")
    tipos = list(config.TIPOS_EVENTO) + ["sin_novedad", "liberado", "dano_unidad"]
    columnas = st.columns(3)
    for i, tipo in enumerate(tipos):
        if columnas[i % 3].button(comun.nombre_tipo(tipo), key=f"btn_{tipo}", use_container_width=True,
                                  type="primary" if tipo == "sin_novedad" else "secondary"):
            enviar({"tramo_id": tramos[tramo], "tipo": tipo, "km": km, "comentario": comentario or None})
            st.rerun()

with pestana_frase:
    st.caption("Ejemplo: “hay un piquete en la ruta 7 a la altura del km 9”. La IA arma el reporte y vos lo confirmás.")
    frase = st.text_area("Qué pasa en el camino", max_chars=400)
    if st.button("Interpretar", disabled=not frase.strip()):
        st.session_state["propuesta"] = ia.interpretar_reporte(c, frase)
    if "propuesta" in st.session_state:
        prop, origen = st.session_state["propuesta"]
        nombre_tramo = next((k for k, v in tramos.items() if v == prop.tramo_id), None)
        with st.container(border=True):
            st.markdown(f"**Entendí:** {comun.nombre_tipo(prop.tipo) if prop.tipo else '¿?'} en "
                        f"{nombre_tramo or 'tramo sin identificar'}" + (f", km {prop.km:g}" if prop.km else ""))
            st.caption(f"Interpretado por: {'IA' if origen == 'llm' else 'reglas (sin IA)'}")
            if prop.tipo and prop.tramo_id:
                x, y = st.columns(2)
                if x.button("Confirmar y enviar", type="primary", use_container_width=True):
                    enviar({"tramo_id": prop.tramo_id, "tipo": prop.tipo, "km": prop.km, "comentario": prop.comentario})
                    st.session_state.pop("propuesta")
                    st.rerun()
                if y.button("Descartar", use_container_width=True):
                    st.session_state.pop("propuesta"); st.rerun()
            else:
                st.warning("No pude identificar el tipo o el tramo. Usá la pestaña de botones.")

if "ultimo_resultado" in st.session_state:
    ok, mensaje, ref = st.session_state.pop("ultimo_resultado")
    st.success(f"{mensaje}  [{ref}]")

cola = sync.pendientes(c, st.session_state["cola_ids"])
if cola:
    st.subheader("Esperando señal")
    for item in cola:
        st.markdown(f"- {item['operacion']} cargado a las {item['creado_en']}")
    if comun.con_senal() and st.button("Enviar ahora", type="primary"):
        for r in sync.enviar(c, st.session_state["cola_ids"]):
            (st.success if r["ok"] else st.error)(r["mensaje"])
        comun.asegurar_publicado()

st.subheader("Últimos reportes del tramo elegido")
for r in reglas_l18.reportes_recientes(c, tramos[tramo]):
    st.markdown(f"- {r['creado_en']} · {r['chofer']} · {comun.nombre_tipo(r['tipo'])} · {r['estado']} "
                f"<span class='ref'>[rep-{r['id_reporte']}]</span>", unsafe_allow_html=True)
