#!/usr/bin/env bash
# Uso: gh auth login && ./crear_issues.sh OWNER/REPO
set -euo pipefail
REPO="${1:?Pasá OWNER/REPO}"

# Etiquetas
gh label create ayuda-rapida -R "$REPO" --force >/dev/null
gh label create bug -R "$REPO" --force >/dev/null
gh label create datos -R "$REPO" --force >/dev/null
gh label create dia-miercoles -R "$REPO" --force >/dev/null
gh label create extra-condicionado -R "$REPO" --force >/dev/null
gh label create front -R "$REPO" --force >/dev/null
gh label create ia -R "$REPO" --force >/dev/null
gh label create infra -R "$REPO" --force >/dev/null
gh label create l05 -R "$REPO" --force >/dev/null
gh label create l18 -R "$REPO" --force >/dev/null
gh label create nucleo-mvp -R "$REPO" --force >/dev/null
gh label create pitch -R "$REPO" --force >/dev/null
gh label create prep -R "$REPO" --force >/dev/null
gh label create producto -R "$REPO" --force >/dev/null
gh label create requiere-ok-codigo-previo -R "$REPO" --force >/dev/null

# Tarjetas
gh issue create -R "$REPO" --title '[PRE-01] Tablero, repositorio y estructura de la documentación' --body-file scripts/issues/PRE-01.md --label prep --label producto --label infra
gh issue create -R "$REPO" --title '[PRE-02] Confirmar reglas con la organización y los mentores' --body-file scripts/issues/PRE-02.md --label prep --label producto
gh issue create -R "$REPO" --title '[PRE-03] Problema, usuario, caso de uso y argumentos del pitch' --body-file scripts/issues/PRE-03.md --label prep --label producto --label pitch
gh issue create -R "$REPO" --title '[PRE-04] Contrato de datos v1 y listas cerradas' --body-file scripts/issues/PRE-04.md --label prep --label datos --label nucleo-mvp
gh issue create -R "$REPO" --title '[PRE-05] Tramos y rutas de la demo en GeoJSON' --body-file scripts/issues/PRE-05.md --label prep --label datos --label l18
gh issue create -R "$REPO" --title '[PRE-06] Corpus de noticias verificadas' --body-file scripts/issues/PRE-06.md --label prep --label datos --label ia --label l18
gh issue create -R "$REPO" --title '[PRE-07] Prompts, proveedor y evaluación de la IA' --body-file scripts/issues/PRE-07.md --label prep --label ia --label nucleo-mvp
gh issue create -R "$REPO" --title '[PRE-08] Reglas de L18 especificadas con casos de prueba' --body-file scripts/issues/PRE-08.md --label prep --label l18 --label nucleo-mvp
gh issue create -R "$REPO" --title '[PRE-09] Reglas de L05 y datos dispersos de unidades' --body-file scripts/issues/PRE-09.md --label prep --label l05 --label datos --label nucleo-mvp
gh issue create -R "$REPO" --title '[PRE-10] Wireframes de pantallas y prueba técnica de Streamlit con folium' --body-file scripts/issues/PRE-10.md --label prep --label front --label requiere-ok-codigo-previo
gh issue create -R "$REPO" --title '[PRE-11] Entorno de desarrollo listo en todas las laptops' --body-file scripts/issues/PRE-11.md --label prep --label infra
gh issue create -R "$REPO" --title '[PRE-12] Diseño del modo sin señal y la comparación de versiones' --body-file scripts/issues/PRE-12.md --label prep --label l18 --label nucleo-mvp
gh issue create -R "$REPO" --title '[PRE-13] Guion de demo, estructura del pitch y slides base' --body-file scripts/issues/PRE-13.md --label prep --label pitch
gh issue create -R "$REPO" --title '[PRE-14] Ensayo en seco y congelamiento del contrato v1' --body-file scripts/issues/PRE-14.md --label prep --label producto
gh issue create -R "$REPO" --title '[PRE-15] Onboarding de ayudantes y tarjetas de ayuda rápida' --body-file scripts/issues/PRE-15.md --label prep --label producto --label ayuda-rapida
gh issue create -R "$REPO" --title '[DIA-01] Arranque: mentores, alcance final y contrato congelado' --body-file scripts/issues/DIA-01.md --label dia-miercoles --label producto --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-02] Base de datos SQLite y carga de datos semilla' --body-file scripts/issues/DIA-02.md --label dia-miercoles --label datos --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-03] Servidor de IA: extractor de noticias, validación humana y estado.json' --body-file scripts/issues/DIA-03.md --label dia-miercoles --label ia --label l18 --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-04] Motor de reglas de L18 con tests' --body-file scripts/issues/DIA-04.md --label dia-miercoles --label l18 --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-05] Pantalla de mapa y panel del tramo' --body-file scripts/issues/DIA-05.md --label dia-miercoles --label front --label l18 --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-06] Reporte del chofer y confirmación entre dos choferes' --body-file scripts/issues/DIA-06.md --label dia-miercoles --label front --label l18 --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-07] Recomendación de ruta con alternativas y tiempo extra aceptable' --body-file scripts/issues/DIA-07.md --label dia-miercoles --label l18 --label extra-condicionado
gh issue create -R "$REPO" --title '[DIA-08] Modo sin señal y "qué cambió" al reconectar' --body-file scripts/issues/DIA-08.md --label dia-miercoles --label l18 --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-09] Ficha única de unidad con clasificación por IA de los registros dispersos' --body-file scripts/issues/DIA-09.md --label dia-miercoles --label l05 --label ia --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-10] Checklist pre-viaje, puntaje y lista ordenada de unidades a revisar' --body-file scripts/issues/DIA-10.md --label dia-miercoles --label l05 --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-11] Briefing de ingreso generado por IA (extra)' --body-file scripts/issues/DIA-11.md --label dia-miercoles --label ia --label l18 --label extra-condicionado
gh issue create -R "$REPO" --title '[DIA-12] QA, punto de corte de las 11:00 y congelamiento de las 12:00' --body-file scripts/issues/DIA-12.md --label dia-miercoles --label producto --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-13] Pitch final, video de respaldo y ensayo' --body-file scripts/issues/DIA-13.md --label dia-miercoles --label pitch --label nucleo-mvp
gh issue create -R "$REPO" --title '[DIA-14] Documentación final del repositorio' --body-file scripts/issues/DIA-14.md --label dia-miercoles --label producto
echo "Listo: 29 issues creados. Sumalos al Project desde la vista del tablero (Add items > filtrar por repo)."
