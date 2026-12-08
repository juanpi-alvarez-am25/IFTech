"""Pantalla principal del chofer: a dónde voy, por dónde, qué hay en el camino."""
import streamlit as st
from streamlit_folium import st_folium

import comun
from nucleo import ia, reloj

c = comun.con()
estado, es_local = comun.estado_para_mostrar()

st.title("Antes de salir")

if estado is None:
    st.error("Todavía no hay ningún estado descargado en este dispositivo. Conectate a la señal una vez para bajarlo.")
    st.stop()

antiguedad = reloj.hace(estado["generado"], reloj.ahora(c))
if es_local:
    st.markdown(f'<div class="aviso-sin-senal"><b>Sin señal.</b> Mostrando la copia guardada '
                f'(versión {estado["version"]}, descargada {antiguedad}). Los tramos verdes sin verificar '
                f'hace mucho se muestran en gris.</div>', unsafe_allow_html=True)
else:
    st.caption(f"Datos al día — versión {estado['version']} · hora {reloj.legible(reloj.ahora(c))}")

cambios = st.session_state.pop("cambios", None)
if cambios and (cambios["nuevos"] or cambios["cerrados"] or cambios["cambios_color"]):
    with st.container(border=True):
        st.markdown(f"**Qué cambió mientras no tenías señal** (versión {cambios['desde']} → {cambios['hasta']})")
        for e in cambios["nuevos"]:
            st.markdown(f"- Nuevo: {comun.nombre_tipo(e['tipo'])} en {e['tramo']} <span class='ref'>[{e['ref']}]</span>",
                        unsafe_allow_html=True)
        for e in cambios["cerrados"]:
            st.markdown(f"- Ya no está: {comun.nombre_tipo(e['tipo'])} en {e['tramo']}")
        for x in cambios["cambios_color"]:
            st.markdown(f"- {x['tramo']}: {x['antes'] or '—'} → {x['despues']}")

destinos = {r["locacion"]: r for r in estado["rutas"]}
destino = st.selectbox("¿A qué locación vas?", list(destinos))
info = destinos[destino]
reco = info["recomendada"]
tramos = {t["id_tramo"]: t for t in estado["tramos"]}

col_mapa, col_info = st.columns([3, 2], gap="large")

with col_info:
    if reco is None:
        st.error("Todas las rutas a esta locación están cortadas. No salgas sin hablar con la base.")
        ruta = None
    else:
        ruta = next(r for r in info["rutas"] if r["id_ruta"] == reco["id_ruta"])
        st.subheader(f"Ruta: {reco['nombre']}")
        st.markdown(f"Tiempo estimado **{reco['tiempo_total_min']:.0f} min**"
                    + (f" (+{reco['extra_min']:.0f} min sobre la más rápida)" if reco["extra_min"] else ""))
        if reco["supera_extra_aceptable"]:
            st.warning(f"El desvío supera el extra aceptable ({info['extra_aceptable_min']:.0f} min). Avisá a la base.")

    if ruta:
        eventos_ruta = [e for e in estado["eventos"] if e["tramo_id"] in ruta["tramos"]]
        peor = max((tramos[i] for i in ruta["tramos"]),
                   key=lambda t: ["verde", "gris", "amarillo", "rojo"].index(t["color"]))
        lineas, origen = ia.briefing(peor, [e for e in eventos_ruta if e["tramo_id"] == peor["id_tramo"]],
                                     reco, reloj.hace(peor.get("ultima_verificacion"), reloj.ahora(c)))
        with st.container(border=True):
            st.markdown("**Resumen del viaje**")
            for linea in lineas:
                st.markdown(f"- {linea}")
            st.caption(f"Generado por: {'IA' if origen == 'llm' else 'reglas (sin IA)'} — cada dato tiene su referencia.")

        st.markdown("**Tramos del recorrido**")
        for i in ruta["tramos"]:
            t = tramos[i]
            evs = [e for e in estado["eventos"] if e["tramo_id"] == i]
            ver = reloj.hace(t.get("ultima_verificacion"), reloj.ahora(c)) if t.get("ultima_verificacion") else "nunca"
            detalle = "".join(
                f"<p>{comun.nombre_tipo(e['tipo'])}"
                + (f" km {e['km']:g}" if e.get("km") is not None else "")
                + f" · {'reportado por ' + e['choferes'] if e['origen'] == 'chofer' else 'noticia: ' + (e.get('medio') or '')}"
                + f" <span class='ref'>[{e['ref']}]</span></p>"
                for e in evs) or "<p>Sin eventos activos.</p>"
            st.markdown(f"<div class='tarjeta'><h4>{t['nombre']} &nbsp;{comun.chip(t['color'])}</h4>"
                        f"{detalle}<p class='meta'>Última verificación: {ver}</p></div>", unsafe_allow_html=True)

with col_mapa:
    st_folium(comun.mapa(estado, ruta["tramos"] if ruta else None), height=520,
              use_container_width=True, returned_objects=[])
    st.markdown(" ".join(comun.chip(k, v) for k, v in comun.COLOR_TEXTO.items()), unsafe_allow_html=True)
    otras = [r for r in info["rutas"] if not ruta or r["id_ruta"] != ruta["id_ruta"]]
    if otras:
        st.markdown("**Otras rutas**")
        for r in otras:
            st.markdown(f"- {r['nombre']}: " + ("CORTADA" if r["bloqueada"] else f"{r['tiempo_total_min']:.0f} min"))

    antecedentes = [a for a in estado["antecedentes"] if ruta and a["tramo_id"] in ruta["tramos"]]
    if antecedentes:
        with st.expander("Antecedentes en estos tramos (no afectan el color)"):
            for a in antecedentes:
                st.markdown(f"- {a['fecha']}: {comun.nombre_tipo(a['tipo'])} — “{a['cita_textual']}” "
                            f"<span class='ref'>[{a['ref']}]</span>", unsafe_allow_html=True)
