# Ruta Lista — versión unificada con usuarios y roles

Una sola aplicación que junta las dos versiones del proyecto:

- **De IFTech:** el diseño, el menú por pantallas, el resumen del viaje, la validación de noticias con cita textual, las rutas con tiempo estimado, el ranking de flota y la renovación de RTO.
- **De Vaca Muerta Demo:** el modo sin señal confiable (cola guardada, sin duplicados al reintentar, cada usuario con su copia), la calculadora única de colores para servidor y dispositivo, las escrituras "todo o nada" y las fotos de evidencia.
- **Nuevo:** ingreso con usuario y contraseña, vista de chofer y vista de logística, administración de choferes, unidades y tramos, checklist de 10 puntos y modo noche.

## Cómo ejecutarla

Necesitás Python 3.11, 3.12 o 3.13.

**Windows (lo más simple):** doble clic en `iniciar.bat`. La primera vez instala lo necesario (tarda unos minutos) y abre el navegador en http://localhost:8501.

**A mano (Windows, CMD):**

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app/inicio.py
```

**Linux / macOS:**

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app/inicio.py
```

La base de datos de demo se crea sola la primera vez. Para volver a los datos iniciales: entrá como logística → barra lateral → *Control de demo* → *Reiniciar datos de demo* (o `python -m nucleo.db --reiniciar` con la aplicación cerrada).

## Usuarios de la demo

| Rol | Usuario | Contraseña |
|---|---|---|
| Logística | `logistica` | `Logistica2026` |
| Chofer (Ana) | `chofer1` | `Chofer2026a` |
| Chofer (Beto) | `chofer2` | `Chofer2026b` |

Son credenciales de ejemplo y aparecen en la pantalla de ingreso mientras `MODO_DEMO=true`. Antes de un uso real: cambiá las contraseñas y poné `MODO_DEMO=false` en el archivo `.env`.

## Qué ve cada rol

**Chofer**
- *Mapa y estado de tramos*: mapa con los cuatro colores, ruta recomendada, tiempo estimado y resumen del viaje.
- *Reportar el camino*: botones grandes (corte, lluvia, viento, etc.), comentario y foto opcional. El reporte queda a su nombre.
- *Mi cuenta*: cambiar su contraseña.

**Logística** (todo lo demás)
- *Mapa y estado de tramos*, *Validar noticias*, *Versiones publicadas*.
- *Revisión antes de salir*: qué unidad revisar primero, checklist, vencimientos (RTO, seguro, habilitación) y fallas mecánicas.
- *Unidades*: alta por patente, kilometraje, baja.
- *Choferes y usuarios*: alta de choferes, usuario y contraseña inicial, restablecer contraseña, baja.
- *Tramos*: alta de tramos con inicio y fin en el mapa (con vista previa) y de locaciones.

Los permisos se comprueban en cada operación, no solo ocultando el menú: un chofer no puede abrir ni ejecutar nada de logística.

## Reglas y supuestos que conviene conocer

- **Contraseñas:** mínimo 8 caracteres con letras y números. Nunca se guardan: solo su derivación PBKDF2-SHA256 con sal propia. Cinco intentos fallidos bloquean el usuario 5 minutos.
- **Contraseña inicial:** la pone logística (o se genera al azar) y se muestra **una sola vez**. El chofer debe elegir una propia la primera vez que entra.
- **Baja de un chofer:** no borra su historial; le corta el ingreso y la sesión abierta en el momento.
- **Sesión:** dura 12 horas y sobrevive a recargar la página. El identificador de sesión viaja en la dirección del navegador: **no compartas la dirección copiada** con otra persona.
- **Checklist (supuesto a confirmar):** frenos, luces o neumáticos con falla → la unidad **NO PUEDE SALIR**. Cinturones, botiquín y matafuego suman 25 puntos; el resto 20.
- **Colores:** rojo > amarillo > gris > verde. Un reporte solo es amarillo; lo confirma otro chofer y pasa a rojo. Sin verificación en 12 h, gris.
- **Sin señal:** se ve la copia guardada; un reporte propio pinta el tramo de amarillo solo en ese dispositivo; al reconectar se sube la cola en orden y después se baja la versión nueva.
- **Tramo nuevo:** aparece en gris hasta el primer reporte. Si no se suma a una ruta, se ve y se reporta, pero no entra en la ruta recomendada.
- **Modo noche:** interruptor en la barra lateral (y en la pantalla de ingreso). Cada usuario conserva su preferencia.

## Guion de demo sugerido (3 minutos)

1. Entrar como `logistica`: mostrar *Choferes y usuarios*, crear un chofer con usuario → se muestra la contraseña inicial.
2. En otra ventana (de incógnito) entrar como `chofer1`: mapa con cuatro colores; reportar *Corte* con foto → amarillo.
3. En una tercera ventana entrar como `chofer2` y reportar el mismo corte → rojo.
4. Como `chofer1`: apagar *Dispositivo con señal*, reportar *Lluvia* en otro tramo → "1 carga esperando señal", amarillo solo para él. *Control de demo* → +12 h: los verdes viejos pasan a gris.
5. Volver a encender la señal → "Enviado al recuperar señal" y "Qué cambió mientras no tenías señal".
6. Como `logistica`: *Revisión antes de salir* → checklist con frenos en falla → NO PUEDE SALIR; renovar la RTO vencida de AC456EF → vigente.
7. Activar el modo noche.

Para dos choferes a la vez usá ventanas de incógnito o navegadores distintos: cada una es un dispositivo.

## Pruebas

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

91 pruebas: las 49 anteriores más 42 nuevas (`tests/test_unificado.py`) sobre ingreso, permisos, altas, calculadora de colores, cola sin señal, checklist, documentos y fotos.

## Limitaciones

- Demo de hackathon: los datos, coordenadas y enlaces de noticias son de ejemplo. "Sin señal" y la hora se simulan.
- Es una aplicación de un solo servidor con SQLite; para uso real con muchos usuarios hace falta HTTPS y un servidor de base de datos.
- La IA es opcional: sin clave configurada se usan reglas fijas (ver `.env.example`).
- El mapa base se descarga de internet; sin internet se ven los trazos pero no el fondo.

La documentación original del proyecto sigue en `README.md` y en la carpeta `docs/`.
