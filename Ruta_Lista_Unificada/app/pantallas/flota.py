"""Revisión antes de salir (L05): qué unidad revisar primero, checklist pre-viaje,
vencimientos de documentos y fallas mecánicas. Solo logística."""
from datetime import date

import streamlit as st

import comun
from dispositivo import sync
from nucleo import config, reglas_l05
from nucleo.db import filas

usuario = comun.exigir("logistica")
c = comun.con()
e = comun.e
st.title("Revisión antes de salir")
for clave in ("documento_guardado", "checklist_guardado"):
    if aviso := st.session_state.pop(clave, None):
        getattr(st, aviso[0])(aviso[1])

ranking = reglas_l05.ranking(c)
if not ranking:
    st.info("Todavía no hay unidades activas. Cargalas en la pantalla Unidades.")
    st.stop()

st.subheader("Qué unidad revisar primero")
for u in ranking:
    color = "rojo" if u["no_puede_salir"] else ("amarillo" if u["puntaje"] >= 30 else "verde")
    etiqueta = "NO PUEDE SALIR" if u["no_puede_salir"] else u["banda"]
    st.markdown(f"<div class='tarjeta'><h4>{e(u['patente'])} · {e(u['marca_modelo'] or 'Sin modelo')} &nbsp;{comun.chip(color, etiqueta)}"
                f" &nbsp;<span class='ref'>{u['puntaje']} pts</span></h4>"
                f"<p>{e(u['motivos'] or 'Sin motivos de riesgo.')}</p></div>", unsafe_allow_html=True)

st.divider()
patentes = {u["patente"]: u["id_unidad"] for u in ranking}
patente = st.selectbox("Unidad", sorted(patentes), key="unidad_flota")
uid = patentes[patente]
ficha = reglas_l05.ficha(c, uid)

t_check, t_docs, t_taller, t_ficha = st.tabs(["Checklist pre-viaje", "Vencimientos", "Fallas mecánicas", "Ficha de la unidad"])

with t_check:
    choferes = {f["nombre"]: f["id_chofer"]
                for f in filas(c, "SELECT id_chofer, nombre FROM chofer WHERE rol = 'chofer' AND activo = 1 ORDER BY nombre")}
    if not choferes:
        st.info("No hay choferes activos. Cargalos en Choferes y usuarios.")
    else:
        with st.form(f"checklist_{uid}"):
            chofer = st.selectbox("Chofer que va a salir", list(choferes))
            st.caption("Destildá lo que falta o no está en condiciones. Frenos, luces y neumáticos con falla impiden la salida.")
            izquierda, derecha = st.columns(2)
            items = {}
            for columna, (etiqueta, _) in config.ITEMS_CHECKLIST.items():
                destino = derecha if columna in config.ITEMS_DE_ESTADO else izquierda
                items[columna] = destino.checkbox(etiqueta + (" ⛔" if columna in config.ITEMS_BLOQUEAN else ""), value=True)
            guardar_checklist = st.form_submit_button("Guardar checklist", type="primary")
        if guardar_checklist:
            datos = {"unidad_id": uid, "chofer_id": choferes[chofer], "items": items}
            if comun.con_senal():
                r = reglas_l05.registrar_checklist(c, **datos)
                if r["puntaje"]["no_puede_salir"]:
                    aviso = ("error", f"La unidad {patente} NO PUEDE SALIR: " + r["puntaje"]["motivos"])
                elif r["faltantes"]:
                    aviso = ("warning", "Checklist guardado. No pasaron: " + ", ".join(r["faltantes"]))
                else:
                    aviso = ("success", f"Checklist completo. La unidad {patente} puede salir.")
            else:
                datos["fecha"] = comun.reloj.ahora_txt(c)
                sync.encolar(c, "checklist", datos, usuario["id_usuario"])
                aviso = ("info", "Sin señal: el checklist quedó guardado en el dispositivo y se envía al reconectar.")
            st.session_state["checklist_guardado"] = aviso
            st.rerun()
    ultimo = ficha["checklist"]
    if ultimo:
        st.caption(f"Último checklist: {comun.reloj.legible(ultimo['fecha'])} · chofer {ultimo['chofer'] or '—'}")

with t_docs:
    hoy = comun.reloj.ahora(c).date()
    if not ficha["documentos"]:
        st.markdown(comun.chip("gris", "Sin documentos cargados"), unsafe_allow_html=True)
    for d in ficha["documentos"]:
        color = {"vencido": "rojo", "por_vencer": "amarillo", "vigente": "verde"}[d["estado"]]
        st.markdown(f"**{config.TIPOS_DOCUMENTO.get(d['tipo'], d['tipo'])}** — vence {date.fromisoformat(d['vence']):%d/%m/%Y} "
                    f"{comun.chip(color, d['estado'].replace('_', ' '))}", unsafe_allow_html=True)
        if d["tipo"] == "rto" and d["aviso_por_vencer"]:
            st.warning("La RTO sigue vigente, pero está próxima a vencer.")
    if not any(d["tipo"] == "rto" for d in ficha["documentos"]):
        st.markdown(comun.chip("gris", "Sin RTO cargada"), unsafe_allow_html=True)
    st.markdown("**Cargar o renovar un vencimiento**")
    if comun.requiere_senal("actualizar vencimientos"):
        with st.form(f"renovar_documento_{uid}"):
            tipo = st.selectbox("Documento", list(config.TIPOS_DOCUMENTO), format_func=config.TIPOS_DOCUMENTO.get)
            vencimiento = st.date_input("Nueva fecha de vencimiento", value=None, min_value=hoy,
                                        max_value=date(hoy.year + 20, 12, 31), format="DD/MM/YYYY")
            guardar = st.form_submit_button("Guardar vencimiento", type="primary")
        if guardar:
            if vencimiento is None:
                st.error("Seleccioná la fecha de vencimiento.")
            else:
                try:
                    reglas_l05.registrar_documento(c, uid, tipo, vencimiento)
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["documento_guardado"] = (
                        "success", f"{config.TIPOS_DOCUMENTO[tipo]} de {patente} actualizada: vigente hasta el {vencimiento:%d/%m/%Y}.")
                    st.rerun()

with t_taller:
    st.caption("Escribí la falla o lo que hizo el taller como lo dirías. Se clasifica sola por componente; "
               "si se equivoca lo corregís en la ficha y queda marcado como manual.")
    if comun.requiere_senal("cargar fallas mecánicas"):
        with st.form("taller", clear_on_submit=True):
            texto = st.text_area("Falla mecánica o trabajo de taller", max_chars=500,
                                 placeholder="Cambio de pastillas delanteras, el chofer decía que frenaba largo")
            cerrado = st.checkbox("El trabajo quedó resuelto", value=True)
            if st.form_submit_button("Guardar entrada", type="primary") and texto.strip():
                r = reglas_l05.registrar_taller(c, uid, texto, cerrado=cerrado)
                comp = config.ETIQUETA_COMPONENTE.get(r["componente"], "sin clasificar")
                st.success(f"Guardado como {comp} ({r['naturaleza']}) — decidido por {r['origen']}.")
        if st.button("Clasificar registros pendientes"):
            st.info(f"Se clasificaron {reglas_l05.clasificar_pendientes(c)} registros.")

with t_ficha:
    un = ficha["unidad"]
    st.markdown(f"**{e(un['patente'])}** · {e(un['marca_modelo'] or 'Sin modelo')} · {un['km_actual']:,} km "
                f"(último service a los {un['km_ultimo_servicio']:,} km)".replace(",", "."), unsafe_allow_html=True)
    if ficha["motivos"]:
        st.markdown("**Por qué tiene este puntaje**")
        for m in ficha["motivos"]:
            st.markdown(f"- {m['motivo']} — {m['puntos']} pts" + (" (bloquea la salida)" if m["bloquea"] else ""))
    st.markdown("**Historial**")
    if not ficha["registros"]:
        st.caption("Sin registros todavía.")
    opciones = list(config.COMPONENTES)
    for r in ficha["registros"]:
        with st.container(border=True):
            st.markdown(f"{e(r['fecha'])} · {e(r['origen'])} · {e(r['estado'])} — {e(r['descripcion'])}", unsafe_allow_html=True)
            a, b, d = st.columns([2, 1, 1])
            actual = opciones.index(r["componente"]) if r["componente"] in opciones else None
            nuevo = a.selectbox("Componente", opciones, index=actual, key=f"comp_{r['id_registro']}",
                                format_func=lambda x: config.ETIQUETA_COMPONENTE.get(x, x),
                                placeholder="Sin clasificar", disabled=not comun.con_senal())
            b.caption(f"Decidido por: {r['componente_origen'] or '—'}")
            if nuevo and nuevo != r["componente"]:
                reglas_l05.corregir_componente(c, r["id_registro"], nuevo)
                st.rerun()
            if r["estado"] == "abierto" and d.button("Cerrar", key=f"cerrar_{r['id_registro']}", disabled=not comun.con_senal()):
                reglas_l05.cerrar_registro(c, r["id_registro"])
                st.rerun()
