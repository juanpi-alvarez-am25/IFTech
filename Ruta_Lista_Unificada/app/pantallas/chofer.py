"""Mapa y estado de tramos: a dónde voy, por dónde, qué hay en el camino.
La ven los choferes (antes de salir) y logística (para seguir la operación)."""
import streamlit as st
from streamlit_folium import st_folium

import comun
from nucleo import estado_tramo, fotos, ia, reloj

c = comun.con()
u = comun.usuario()
e = comun.e
estado, es_local = comun.estado_para_mostrar()

st.title("Antes de salir" if u["rol"] == "chofer" else "Mapa y estado de tramos")

if estado is None:
    st.error("Todavía no hay ningún estado descargado en este dispositivo. Conectate a la señal una vez para bajarlo.")
    st.stop()

ahora = reloj.ahora(c)
if es_local:
    st.markdown(f'<div class="aviso-sin-senal"><b>Sin señal.</b> Mostrando la copia guardada '
                f'(versión {estado["version"]}, descargada {reloj.hace(estado["generado"], ahora)}). '
                f'Los tramos verdes sin verificar hace mucho se muestran en gris.</div>', unsafe_allow_html=True)
else:
    st.caption(f"Datos al día — versión {estado['version']} · hora {reloj.legible(ahora)}")

tramos = {t["id_tramo"]: t for t in estado["tramos"]}


def tarjeta_tramo(t: dict) -> None:
    eventos = [ev for ev in estado["eventos"] if ev["tramo_id"] == t["id_tramo"]]
    ver = reloj.hace(t["ultima_verificacion"], ahora) if t.get("ultima_verificacion") else "nunca"
    detalle = "".join(
        f"<p>{e(comun.nombre_tipo(ev['tipo']))}"
        + (f" km {ev['km']:g}" if ev.get("km") is not None else "")
        + " · " + e("reportado por " + ev["choferes"] if ev["origen"] == "chofer" else "noticia: " + (ev.get("medio") or ""))
        + (f" · “{e(ev['comentario'])}”" if ev.get("comentario") else "")
        + f" <span class='ref'>[{e(ev['ref'])}]</span></p>"
        for ev in eventos) or "<p>Sin eventos activos.</p>"
    if t.get("en_cola"):
        detalle += f"<p>Tenés {t['en_cola']} reporte(s) de este tramo esperando señal.</p>"
    st.markdown(f"<div class='tarjeta'><h4>{e(t['nombre'])} &nbsp;{comun.chip(t['color'])}</h4>"
                f"{detalle}<p class='meta'>Última verificación: {ver}</p></div>", unsafe_allow_html=True)
    for ev in eventos:
        archivo = fotos.ruta(ev.get("foto"))
        if archivo:
            with st.expander(f"Foto del reporte {ev['ref']}"):
                st.image(str(archivo), use_container_width=True)


destinos = {r["locacion"]: r for r in estado["rutas"]}
destino = st.selectbox("¿A qué locación vas?" if u["rol"] == "chofer" else "Locación", list(destinos))
info = destinos[destino]
reco = info["recomendada"]

col_mapa, col_info = st.columns([3, 2], gap="large")

with col_info:
    ruta = None
    if not info["rutas"]:
        st.info("Todavía no hay rutas cargadas hacia esta locación.")
    elif reco is None:
        st.error("Todas las rutas a esta locación están cortadas. No salgas sin hablar con la base.")
    else:
        ruta = next(r for r in info["rutas"] if r["id_ruta"] == reco["id_ruta"])
        st.subheader(f"Ruta: {reco['nombre']}")
        st.markdown(f"Tiempo estimado **{reco['tiempo_total_min']:.0f} min**"
                    + (f" (+{reco['extra_min']:.0f} min sobre la más rápida)" if reco["extra_min"] else ""))
        if reco["supera_extra_aceptable"]:
            st.warning(f"El desvío supera el extra aceptable ({info['extra_aceptable_min']:.0f} min). Avisá a la base.")

    if ruta:
        peor = max((tramos[i] for i in ruta["tramos"]), key=lambda t: estado_tramo.PRIORIDAD.index(t["color"]))
        lineas, origen = ia.briefing(peor, [ev for ev in estado["eventos"] if ev["tramo_id"] == peor["id_tramo"]],
                                     reco, reloj.hace(peor.get("ultima_verificacion"), ahora))
        with st.container(border=True):
            st.markdown("**Resumen del viaje**")
            for linea in lineas:
                st.markdown(f"- {linea}")
            st.caption(f"Generado por: {'IA' if origen == 'llm' else 'reglas (sin IA)'} — cada dato tiene su referencia.")

        st.markdown("**Tramos del recorrido**")
        for i in ruta["tramos"]:
            tarjeta_tramo(tramos[i])

with col_mapa:
    st_folium(comun.mapa(estado, ruta["tramos"] if ruta else None), height=520,
              use_container_width=True, returned_objects=[], key=f"mapa_{comun.modo()}")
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
                st.markdown(f"- {e(a['fecha'])}: {e(comun.nombre_tipo(a['tipo']))} — “{e(a['cita_textual'])}” "
                            f"<span class='ref'>[{e(a['ref'])}]</span>", unsafe_allow_html=True)

with st.expander(f"Todos los tramos ({len(tramos)})"):
    for t in estado["tramos"]:
        tarjeta_tramo(t)
