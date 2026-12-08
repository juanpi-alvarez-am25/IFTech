#!/usr/bin/env bash
# Configura el repo en GitHub: integrantes, issues, Project y protección de main.
# Requisitos: gh instalado y logueado con permisos de admin
#   gh auth login
#   gh auth refresh -s project
# Uso (desde la raíz del repo, ya subido a GitHub):
#   ./scripts/configurar_repo.sh OWNER/REPO
set -euo pipefail
REPO="${1:?Pasá OWNER/REPO, por ejemplo juanpi-alvarez-am25/IFTech}"
OWNER="${REPO%%/*}"

# 1. Integrantes. Completar con los usuarios de GitHub reales.
COLABORADORES=(
  # "usuario-pablo"
  # "usuario-kevin"
  # "usuario-bryan"
  # "usuario-julieta"
  # "usuario-fausto"
  # "usuario-santino"
)
for u in "${COLABORADORES[@]}"; do
  gh api -X PUT "repos/$REPO/collaborators/$u" -f permission=push >/dev/null && echo "Invitado: $u"
done

# 2. Etiquetas e issues (crea las 29 tarjetas PRE y DIA).
./scripts/crear_issues.sh "$REPO"

# 3. GitHub Project y carga de todos los issues.
NUM=$(gh project create --owner "$OWNER" --title "Ruta Lista - Hackathon" --format json --jq '.number')
echo "Project creado: #$NUM"
for url in $(gh issue list -R "$REPO" --state open --limit 200 --json url --jq '.[].url'); do
  gh project item-add "$NUM" --owner "$OWNER" --url "$url" >/dev/null
done
gh project link "$NUM" --owner "$OWNER" --repo "$REPO" >/dev/null || true

# 4. Proteger main: cambios por PR con al menos 1 revisión.
gh api -X PUT "repos/$REPO/branches/main/protection" --input - <<'JSON'
{
  "required_status_checks": null,
  "enforce_admins": false,
  "required_pull_request_reviews": { "required_approving_review_count": 1 },
  "restrictions": null
}
JSON
echo "main protegida."
echo "Link del tablero: https://github.com/users/$OWNER/projects/$NUM"
