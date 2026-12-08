"""Validación humana de noticias: la IA propone, una persona aprueba (H12)."""
import streamlit as st

import comun
from nucleo import config
from nucleo.db import filas
from servidor import extraer, validar

c = comun.con()
st.title("Validar noticias")
st.caption("La IA lee noticias y propone eventos con la cita textual de donde lo sacó. "
           "Nada se pinta en el mapa hasta que un validador lo aprueba.")

revisores = {f"{f['nombre']} ({f['rol']})": f["id_chofer"]
             for f in filas(c, "SELECT id_chofer, nombre, rol FROM chofer ORDER BY rol DESC")}
revisor = st.selectbox("Quién revisa", list(revisores))

with st.expander("Procesar noticias nuevas"):
    st.caption(f"Lee {config.NOTICIAS_CSV.name} (fecha, medio, url, texto). Las URLs ya procesadas se saltean.")
    if st.button("Procesar CSV de noticias", type="primary"):
        r = extraer.procesar(c, extraer.leer_csv(config.NOTICIAS_CSV))
        st.success(f"Procesadas {r['procesadas']}, ya vistas {r['ya_vistas']}, propuestas {len(r['creados'])}, "
                   f"sin eventos {r['sin_eventos']}.")
        for m in r["revision_manual"]:
            st.warning(f"Sin tramo identificado: {m['tipo']} — “{m['cita']}”")
    texto = st.text_area("O pegá una noticia suelta", max_chars=3000)
    url = st.text_input("URL de la noticia")
    if st.button("Procesar esta noticia", disabled=not (texto.strip() and url.strip())):
        r = extraer.procesar(c, [{"fecha": comun.reloj.ahora_txt(c), "medio": "Carga manual", "url": url, "texto": texto}])
        st.success(f"Propuestas: {len(r['creados'])}")

pendientes = validar.pendientes(c)
st.subheader(f"Pendientes ({len(pendientes)})")
if not pendientes:
    st.info("No hay noticias esperando validación.")
for e in pendientes:
    with st.container(border=True):
        st.markdown(f"**{comun.nombre_tipo(e['tipo'])}** en {e['tramo']}" + (f", km {e['km']:g}" if e["km"] else "")
                    + f" <span class='ref'>[{e['id_evento']}]</span>", unsafe_allow_html=True)
        st.markdown(f"> {e['cita_textual']}")
        st.caption(f"{e['medio']} · {e['fecha_fuente']} · extraído por {e['extraido_por']} · {e['url_fuente']}")
        a, b, _ = st.columns([1, 1, 3])
        try:
            if a.button("Aprobar", key=f"ok_{e['id_evento']}", type="primary", use_container_width=True):
                validar.aprobar(c, e["id_evento"], revisores[revisor]); comun.asegurar_publicado(); st.rerun()
            if b.button("Descartar", key=f"no_{e['id_evento']}", use_container_width=True):
                validar.descartar(c, e["id_evento"], revisores[revisor]); comun.asegurar_publicado(); st.rerun()
        except PermissionError as err:
            st.error(str(err))

revisados = validar.revisados(c)
if revisados:
    st.subheader("Revisados recientemente")
    for e in revisados:
        st.markdown(f"- [{e['id_evento']}] {comun.nombre_tipo(e['tipo'])} en {e['tramo']}: "
                    f"{'aprobado' if e['validado'] else 'descartado'} por {e['revisor']} ({e['revisado_en']})")
