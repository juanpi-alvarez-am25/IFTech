**Área:** Infra -- **Responsable:** Pablo Ruiz Diaz -- **Apoyo:** Fausto Kegel -- **Estimación:** 2 h -- **Fecha límite:** martes 8, 21:00 -- **Depende de:** PRE-10 (versiones) -- **Etiquetas:** `prep` `infra`

COMO integrante del equipo QUIERO llegar el miércoles con todo instalado y probado PARA no perder la primera hora instalando librerías con el wifi del evento.

**DESCRIPCIÓN**
Definir la versión de Python y las dependencias **con versión fija**, y armar una guía de instalación de un solo comando. Descargar las dependencias en una carpeta local como respaldo por si el wifi falla. Cada integrante confirma en el grupo que puede correr una app Streamlit de prueba.

**CRITERIOS DE ACEPTACIÓN**
- `requirements.txt` con versiones fijas: streamlit, folium, streamlit-folium, streamlit-autorefresh, pydantic, pytest y el SDK del proveedor de IA (si aplica), o `httpx`.
- `README.md` tiene la sección "Cómo correr" (crear el venv, instalar, `streamlit run dispositivo/app.py`).
- `.env.example` tiene los nombres de las variables (sin valores) y `.env` está en el `.gitignore`.
- Los 7 integrantes confirmaron en el grupo que el entorno les funciona.
- Hay una carpeta `wheels/` en un pendrive o drive compartido con `pip download -r requirements.txt`.

**TAREAS TÉCNICAS**
- [ ] Fijar la versión de Python (por ejemplo, 3.11) y avisar
- [ ] Escribir `requirements.txt` con las versiones probadas en PRE-10
- [ ] Escribir `.env.example` y el `.gitignore`
- [ ] Escribir la sección "Cómo correr" en el README
- [ ] Correr `pip download` y compartir la carpeta de respaldo
- [ ] Juntar la confirmación de los 7 en el grupo
- [ ] Preparar la lista de cosas para llevar: cargadores, alargue, adaptador HDMI y hotspot
