**Área:** Producto -- **Responsable:** Juan Alvarez -- **Apoyo:** Pablo Ruiz Diaz -- **Estimación:** 2 h -- **Fecha límite:** lunes 7, 23:00 -- **Depende de:** — -- **Etiquetas:** `prep` `producto` `infra`

COMO equipo QUIERO tener el tablero, el repo y el esqueleto de la documentación desde hoy PARA que cada uno sepa dónde escribir lo suyo y qué tarjeta le toca, sin juntar todo a último momento.

**DESCRIPCIÓN**
Crear el GitHub Project con columnas *Backlog / Lunes-Martes / Miércoles / En curso / En revisión / Hecho* y cargar todas las tarjetas de este plan (usar `crear_issues.sh`). Crear el repo con la estructura de carpetas de la sección "Arquitectura" y el esqueleto de `docs/`. Si la organización todavía no confirmó si se permite código previo (H16), el repo queda **solo con documentación y datos**.

**CRITERIOS DE ACEPTACIÓN**
- Existe el GitHub Project con todas las tarjetas PRE y DIA, cada una con responsable, etiquetas y estimación.
- Existe el repo con `README.md` (índice) y `docs/` con `arquitectura.md`, `decisiones-tecnicas.md`, `plan-ia.md`, `limitaciones.md`, `cambios.md` y `respuestas-organizacion.md`.
- Cada sección pendiente tiene un `TODO (nombre)` con su responsable.
- `docs/decisiones-tecnicas.md` tiene cargadas las decisiones H1 a H19 de este plan.
- Existen las plantillas de issue (`.github/ISSUE_TEMPLATE/tarjeta.md`) y de Pull Request (`.github/pull_request_template.md`).
- `main` está protegida: los cambios entran por Pull Request con al menos una revisión.

**TAREAS TÉCNICAS**
- [ ] Crear el repo `ruta-lista` (o el nombre que se elija) y sumar a los 7 integrantes
- [ ] Crear las carpetas `docs/`, `datos/`, `nucleo/`, `servidor/`, `dispositivo/` y `tests/` con un `.gitkeep`
- [ ] Escribir `README.md` con el índice y la frase del pitch
- [ ] Crear los archivos de `docs/` con sus secciones y TODO
- [ ] Copiar H1 a H19 a `docs/decisiones-tecnicas.md`
- [ ] Crear las plantillas de issue y de PR (con un checklist: "corre local", "no cambia el contrato sin aviso", "tests")
- [ ] Crear las etiquetas y correr `crear_issues.sh`
- [ ] Configurar la protección de `main`
- [ ] Compartir el link del tablero en el grupo
