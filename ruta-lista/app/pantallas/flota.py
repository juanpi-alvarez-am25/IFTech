"""Flota (L05): ranking de riesgo, ficha de unidad, checklist pre-viaje y entradas de taller."""
import streamlit as st

import comun
from dispositivo import sync
from nucleo import config, reglas_l05
from nucleo.db import filas

c = comun.con()
st.title("Flota y checklist")

ranking = reglas_l05.ranking(c)
st.subheader("Qué unidad revisar primero")
for u in ranking:
    color = "rojo" if u["no_puede_salir"] else ("amarillo" if u["puntaje"] >= 30 else "verde")
    etiqueta = "NO PUEDE SALIR" if u["no_puede_salir"] else u["banda"]
    st.markdown(f"<div class='tarjeta'><h4>{u['patente']} · {u['marca_modelo']} &nbsp;{comun.chip(color, etiqueta)}"
                f" &nbsp;<span class='ref'>{u['puntaje']} pts</span></h4>"
                f"<p>{u['motivos'] or 'Sin motivos de riesgo.'}</p></div>", unsafe_allow_html=True)

st.divider()
patentes = {u["patente"]: u["id_unidad"] for u in ranking}
patente = st.selectbox("Unidad", list(patentes))
uid = patentes[patente]
ficha = reglas_l05.ficha(c, uid)

t_check, t_taller, t_ficha = st.tabs(["Checklist pre-viaje", "Entrada de taller (IA)", "Ficha de la unidad"])

with t_check:
    choferes = {f["nombre"]: f["id_chofer"] for f in filas(c, "SELECT id_chofer, nombre FROM chofer WHERE rol = 'chofer'")}
    with st.form("checklist"):
        chofer = st.selectbox("Chofer", list(choferes))
        items = {col: st.checkbox(etq, value=True) for col, (etq, _) in config.ITEMS_CHECKLIST.items()}
        if st.form_submit_button("Guardar checklist", type="primary"):
            datos = {"unidad_id": uid, "chofer_id": choferes[chofer], "items": items}
            if comun.con_senal():
                r = reglas_l05.registrar_checklist(c, **datos)
                if r["puntaje"]["no_puede_salir"]:
                    st.error("La unidad NO PUEDE SALIR: " + r["puntaje"]["motivos"])
                elif r["faltantes"]:
                    st.warning("Guardado. Faltantes: " + ", ".join(r["faltantes"]))
                else:
                    st.success("Checklist completo. La unidad puede salir.")
            else:
                datos["fecha"] = comun.reloj.ahora_txt(c)
                st.session_state["cola_ids"].append(sync.encolar(c, "checklist", datos))
                st.info("Sin señal: guardado en el teléfono, se envía al reconectar.")

with t_taller:
    st.caption("Escribí lo que hizo el taller como lo dirías. La IA decide el componente; "
               "si se equivoca lo corregís en la ficha y queda marcado como manual.")
    with st.form("taller", clear_on_submit=True):
        texto = st.text_area("Entrada de taller", max_chars=500,
                             placeholder="Cambio de pastillas delanteras, el chofer decía que frenaba largo")
        cerrado = st.checkbox("El trabajo quedó resuelto", value=True)
        if st.form_submit_button("Guardar entrada", type="primary") and texto.strip():
            r = reglas_l05.registrar_taller(c, uid, texto, cerrado=cerrado)
            comp = config.ETIQUETA_COMPONENTE.get(r["componente"], "sin clasificar")
            st.success(f"Guardado como {comp} ({r['naturaleza']}) — decidido por {r['origen']}.")
    if st.button("Clasificar registros pendientes con IA"):
        st.info(f"Se clasificaron {reglas_l05.clasificar_pendientes(c)} registros.")

with t_ficha:
    u = ficha["unidad"]
    st.markdown(f"**{u['patente']}** · {u['marca_modelo']} · {u['km_actual']:,} km "
                f"(último service a los {u['km_ultimo_servicio']:,} km)".replace(",", "."))
    if ficha["motivos"]:
        st.markdown("**Por qué tiene este puntaje**")
        for m in ficha["motivos"]:
            st.markdown(f"- {m['motivo']} — {m['puntos']} pts" + (" (bloquea la salida)" if m["bloquea"] else ""))
    st.markdown("**Documentos**")
    for d in ficha["documentos"]:
        color = {"vencido": "rojo", "por_vencer": "amarillo", "vigente": "verde"}[d["estado"]]
        st.markdown(f"{d['tipo']} — vence {d['vence']} {comun.chip(color, d['estado'].replace('_', ' '))}",
                    unsafe_allow_html=True)
    st.markdown("**Historial**")
    opciones = list(config.COMPONENTES)
    for r in ficha["registros"]:
        with st.container(border=True):
            st.markdown(f"{r['fecha']} · {r['origen']} · {r['estado']} — {r['descripcion']}")
            a, b, d = st.columns([2, 1, 1])
            actual = opciones.index(r["componente"]) if r["componente"] in opciones else None
            nuevo = a.selectbox("Componente", opciones, index=actual, key=f"comp_{r['id_registro']}",
                                format_func=lambda x: config.ETIQUETA_COMPONENTE.get(x, x),
                                placeholder="Sin clasificar")
            b.caption(f"Decidido por: {r['componente_origen'] or '—'}")
            if nuevo and nuevo != r["componente"]:
                reglas_l05.corregir_componente(c, r["id_registro"], nuevo); st.rerun()
            if r["estado"] == "abierto" and d.button("Cerrar", key=f"cerrar_{r['id_registro']}"):
                reglas_l05.cerrar_registro(c, r["id_registro"]); st.rerun()
