# Decisiones técnicas

> Responsable: Juan Alvarez. Cada decisión es un supuesto del equipo. Si un mentor o la organización la cambia, se actualiza acá y se anota en `cambios.md`.

| Estado | Significado |
|---|---|
| Vigente | Decidido, se programa así |
| A validar | Supuesto que se confirma con mentores el miércoles 8:00 |

## H1. Las rutas alternativas figuraban a la vez como "núcleo" y como "extra"
- **Problema:** el mentor las puso en el núcleo ("rutas precalculadas con alternativas, penalización por incidentes y tiempo extra aceptable") y nuestro documento las mandó a "extra".
- **Solución:** hacer una **versión liviana dentro del núcleo, con condición**. Hay 2 destinos con 2 rutas precalculadas cada uno. Cada ruta es una lista de tramos con un tiempo base. La app recomienda la ruta con menor tiempo penalizado. Si L18 anda de punta a punta a las 11:00, se programa (tarjeta DIA-07). Si no, se cae sin afectar el resto.
- **Para qué sirve:** da el momento fuerte que sugirió el mentor: *"alguien reporta un corte y la ruta recomendada cambia al instante"*.

## H2. Las noticias son viejas y los reportes vencen a las 24 h
- **Problema:** si una noticia de hace 3 semanas vence a las 24 h, en la demo todos los tramos con noticias quedan vencidos. Cambiarles la fecha sería falsear datos.
- **Solución:** separar dos usos de las noticias.
  1. **Antecedentes del tramo (riesgo histórico):** las noticias de cortes, protestas o clima se muestran con su **fecha real** en una sección "Antecedentes", por ejemplo *"4 cortes por protesta en los últimos 12 meses"*. No pintan el color de hoy.
  2. **Estado estructural vigente:** las noticias sobre el estado del camino (baches, ripio deteriorado, obra) siguen **vigentes 30 días** o hasta que aparezca una noticia o reporte de reparación. Estas sí pueden pintar el tramo.
- **Resultado:** las noticias dan el contexto y el riesgo de base, y los choferes dan lo que pasa hoy. Es honesto y además se explica bien en el pitch.

## H3. El verde exige un "dato reciente", pero un tramo sin problemas no genera datos
- **Problema:** si nadie reporta nada en un tramo, nunca hay dato reciente, así que el tramo nunca puede estar verde.
- **Solución:** agregar al formulario del chofer el tipo **"Sin novedad / tramo OK"**. Cuenta como verificación del tramo pero no crea un evento. Llevar el registro cuesta un toque.

## H4. No estaba definido cuándo dos reportes hablan del "mismo evento"
- **Solución (regla de coincidencia):** dos reportes son el mismo evento si tienen **el mismo tramo**, **el mismo tipo**, el primero sigue vigente, vienen de **choferes distintos** y, si los dos cargaron km, la diferencia es de **2 km o menos**.
- El mismo chofer reportando dos veces **no suma** confirmaciones. Eso evita que alguien "confirme" su propio reporte.

## H5. No estaba definido cómo sale un tramo del rojo
- **Solución:** un evento confirmado se cierra si pasa una de estas dos cosas:
  1. **2 choferes distintos** reportan "Sin novedad" o "Liberado" en ese tramo después del evento, o
  2. se cumple su **vigencia**, que depende del tipo (ver tabla en H8).
- Un solo "Liberado" lo pasa a **amarillo "posiblemente liberado"**, de forma simétrica a la regla de confirmación.

## H6. Dos pestañas como dos choferes no funciona con Streamlit si el estado vive en la sesión
- **Problema:** `st.session_state` es independiente en cada pestaña, así que el chofer 2 nunca vería el reporte del chofer 1.
- **Solución:** todo el estado compartido vive en **SQLite**. Cada pestaña elige su identidad con un selector "Soy: chofer Ana / chofer Beto / jefe de logística", sin login, porque el login queda afuera del alcance. La pantalla del mapa se refresca sola cada 3 segundos con `streamlit-autorefresh`, o con un botón "Actualizar" como plan B.

## H7. "Mapa sin tiles" contra folium, que usa tiles por defecto
- **Solución:** `folium.Map(tiles=None)` con las líneas GeoJSON de los tramos y un contorno simple de la zona como fondo. Si hay internet, un switch puede activar los tiles de OSM como referencia, con su atribución. La demo nunca depende de ellos.

## H8. Los umbrales y las vigencias por tipo no estaban definidos
Estos son supuestos declarados que se validan con los mentores (PRE-02). Viven en un único archivo, `nucleo/config.py`, para poder cambiarlos en 10 segundos.

| Tipo | Vigencia de un reporte pendiente | Vigencia de un evento confirmado | Penalización en la ruta |
|---|---|---|---|
| Corte | 24 h | 24 h, se renueva con cada confirmación | Ruta bloqueada |
| Protesta | 24 h | 24 h | Ruta bloqueada |
| Viento / lluvia / nieve | 12 h | 12 h | +30 min |
| Tramo en mal estado / bache | 24 h | 30 días o hasta un reporte de reparación | +20 min |
| Daño en la unidad | No afecta al tramo, va a L05 | — | — |
| Sin novedad / liberado | No crea evento, renueva la verificación | — | — |

- **Antigüedad para el gris "sin verificar":** 12 h desde la última verificación.
- **Amarillo:** suma +10 min de penalización por incertidumbre.
- **Tiempo extra aceptable:** 45 min, editable en pantalla.

## H9. Prioridad de colores cuando se cumplen varias condiciones
Orden de evaluación: **rojo > amarillo > gris > verde**. Si un tramo tiene un evento rojo y además el dato es viejo, porque estás sin señal, se muestra **rojo con la etiqueta "dato de hace X h"**. El riesgo no se esconde nunca.

## H10. El puntaje de L05 con pesos "Mayor / Alto / Medio" no se puede calcular
**Solución:** pasarlo a números, con bandas de acción.

| Regla | Puntos |
|---|---|
| Falla repetida: mismo componente con 2 o más registros en 180 días | +40, más 10 por cada registro extra (tope 60) |
| Daño abierto | +30 por componente |
| Faltante en el último checklist | +20 (+25 si es matafuego o botiquín) |
| Documento que vence en 30 días o menos | +15 |
| Documento vencido | +40 y **la unidad no puede salir** |
| Km desde el último servicio por encima de 15.000 | +10 (+20 por encima de 20.000) |

**Bandas:** 60 o más es "Revisar antes del próximo viaje", de 30 a 59 es "Revisar en el próximo servicio" y menos de 30 es "Sin acción". Al lado de cada unidad se muestra el motivo, por ejemplo: *"Frenos: 3 registros en 6 meses (checklist, chofer y taller)"*.

## H11. "Documento que vence antes del próximo servicio" no se puede calcular sin fecha de servicio
- **Solución:** usar una **ventana fija de 30 días** como supuesto declarado. Opcionalmente, estimar el próximo servicio como `(15.000 − km desde el último servicio) / km por día promedio` si sobra tiempo.

## H12. La falla repetida depende de que los registros dispersos usen el mismo componente, pero el cuaderno del taller está en texto libre
- **Problema:** el taller escribe *"cambio pastillas tren delantero"*, el chofer escribe *"frena largo"* y el checklist dice *"ruido al frenar"*. Con texto libre, nunca coinciden.
- **Solución:** **la IA clasifica cada registro** en la lista cerrada de componentes (ver uso IA-2). Este es el uso de IA que más valor le da a L05 y responde de forma directa al pedido de que la IA sea útil y no decorativa.

## H13. La validación humana no tenía responsable ni pantalla
- **Solución:** una página **"Validar eventos"** del lado del servidor. Muestra lo que extrajo la IA junto al texto original y el link. Un integrante aprueba, corrige o descarta cada evento. Solo lo aprobado entra a `estado.json`. **Responsable: Julieta**, con apoyo de un ayudante. Esta pantalla también sirve en la demo para mostrar la IA trabajando con control humano.

## H14. La cola sin señal no tiene sentido en Streamlit, que corre en el servidor
- **Solución:** declarar la **simulación de forma explícita**. El módulo `dispositivo/` mantiene `cache/copia_local.json` y una tabla `cola_local`. El switch "Sin señal" hace que la app lea solo la copia local y guarde los reportes en la cola. Al volver la señal, sube la cola y compara versiones. En una app real, esto lo haría el celular con almacenamiento local. Se cuenta así en el pitch.

## H15. El "plan B de front" (FastAPI + HTML) duplica el trabajo con un equipo grande
- **Solución:** **un solo front: Streamlit**. Se elimina el plan B de front. Los ayudantes que sobren van a QA, datos y pitch, no a un segundo front. Menos riesgo de integración.

## H16. No se sabe si se puede llevar código hecho antes del evento
- **Problema:** muchas hackathons solo permiten preparar ideas y datos, no código.
- **Solución:** **preguntarlo hoy** a la organización (PRE-02). Mientras tanto, el lunes y el martes se prepara todo lo que **seguro está permitido**: documentación, datos, prompts, reglas y casos de prueba, wireframes y entorno instalado. Las tarjetas con código previo llevan la etiqueta `requiere-ok-codigo-previo`. Si la respuesta es "no", ese código se usa como **práctica y se descarta**, y el miércoles se reescribe rápido con IA a partir de las especificaciones, que es justamente lo que permite avanzar mucho ese día.

## H17. Un equipo grande el miércoles puede trabarse en lugar de acelerar
- **Solución:**
  1. **Dueños fijos por módulo**: cada integrante del equipo es responsable de una carpeta.
  2. **Un integrador técnico (Pablo)** hace los merges a `main` cada 30 minutos.
  3. Los **ayudantes no reciben módulos**: toman tarjetas cortas con la etiqueta `ayuda-rapida` del tablero, de 20 a 40 minutos cada una (QA, datos, fotos, slides, tests).
  4. El contrato de datos se **congela a las 9:15**. Cambiarlo requiere avisar a Pablo.

## H18. Para mostrar "dato de hace X h" en 3 minutos de demo hace falta mover el tiempo
- **Solución:** un **reloj de demo** en `nucleo/reloj.py`, con un botón "Simular que pasaron 14 h". Toda la lógica usa `reloj.ahora()` y nunca `datetime.now()` directo. Así se muestra el gris y los vencimientos en vivo.

## H19. La identidad del chofer y las fotos
- **Identidad:** un selector de chofer, sin login (queda afuera del alcance).
- **Fotos:** son opcionales y se guardan en `datos/fotos/`. Para la demo se precargan 3 o 4 fotos propias o con licencia libre, siempre con su origen.

## Pendientes de validar con mentores

- H8: umbrales y vigencias por tipo (TODO Juan: llevar la tabla impresa a las 8:00).
- H10: pesos del puntaje de L05 (TODO Santino).
- H16: si se permite código previo (TODO Juan, ver respuestas-organizacion.md).
