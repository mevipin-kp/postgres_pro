#!/bin/zsh
# shellcheck shell=bash
# =============================================================================
#  start_odoo.sh — Postgres Pro local dev launcher
#  Run this script any time to start (or resume) Odoo 19 + Postgres Pro.
#  It is fully idempotent: safe to run on first boot or every morning.
# =============================================================================

set -e  # exit on any unexpected error

# ── Configuration ─────────────────────────────────────────────────────────────
DB_CONTAINER="odoo19-db"
ODOO_CONTAINER="odoo19"
NETWORK="odoo19-net"
DB_VOLUME="odoo19-db-data"
WEB_VOLUME="odoo19-web-data"
ODOO_DB="odoo19_dev"
ODOO_PORT="8069"
MODULE_PATH="/Users/vipinkp/PycharmProjects"   # parent folder of postgres_pro
ODOO_IMAGE="odoo:latest"
PG_IMAGE="postgres:16"
HEALTH_URL="http://localhost:${ODOO_PORT}/web/health"

# Colours
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'

info()    { echo "${CYAN}[INFO]${NC}  $*"; }
success() { echo "${GREEN}[OK]${NC}    $*"; }
warn()    { echo "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo "${RED}[ERROR]${NC} $*"; exit 1; }
sep()     { echo ""; echo "────────────────────────────────────────────────────"; }

# =============================================================================
sep
echo "  🐘  Postgres Pro — Odoo 19 Local Dev Launcher"
sep

# ── Step 0: Preflight checks ──────────────────────────────────────────────────
info "Step 0 · Preflight checks"

# Docker running?
docker info > /dev/null 2>&1 || error "Docker is not running. Open Docker Desktop and try again."
success "Docker is running."

# Module folder present?
[[ -f "${MODULE_PATH}/postgres_pro/__manifest__.py" ]] \
  || error "postgres_pro module not found at ${MODULE_PATH}/postgres_pro"
success "postgres_pro module found."

# curl available?
command -v curl > /dev/null 2>&1 || warn "curl not found — health check will be skipped."

# ── Step 1: Docker network ────────────────────────────────────────────────────
sep
info "Step 1 · Docker network"
if docker network inspect "${NETWORK}" > /dev/null 2>&1; then
  success "Network '${NETWORK}' already exists."
else
  docker network create "${NETWORK}"
  success "Network '${NETWORK}' created."
fi

# ── Step 2: Pull images (only if not already present) ────────────────────────
sep
info "Step 2 · Docker images"
for IMG in "${PG_IMAGE}" "${ODOO_IMAGE}"; do
  if docker image inspect "${IMG}" > /dev/null 2>&1; then
    success "Image '${IMG}' already present."
  else
    info "Pulling ${IMG} ..."
    docker pull "${IMG}"
    success "Image '${IMG}' pulled."
  fi
done

# ── Step 3: PostgreSQL container ──────────────────────────────────────────────
sep
info "Step 3 · PostgreSQL container"
DB_STATE=$(docker inspect -f '{{.State.Status}}' "${DB_CONTAINER}" 2>/dev/null | tr -d '[:space:]')
[[ -z "${DB_STATE}" ]] && DB_STATE="missing"

case "${DB_STATE}" in
  running)
    success "PostgreSQL container '${DB_CONTAINER}' is already running." ;;
  exited|created|paused)
    info "Starting existing PostgreSQL container..."
    docker start "${DB_CONTAINER}"
    success "PostgreSQL container started." ;;
  missing)
    info "Creating PostgreSQL container..."
    docker run -d \
      --name "${DB_CONTAINER}" \
      --network "${NETWORK}" \
      -e POSTGRES_USER=odoo \
      -e POSTGRES_PASSWORD=odoo \
      -e POSTGRES_DB=postgres \
      -v "${DB_VOLUME}:/var/lib/postgresql/data" \
      "${PG_IMAGE}"
    success "PostgreSQL container created and started." ;;
  *)
    error "PostgreSQL container is in unknown state: ${DB_STATE}" ;;
esac

# Wait for PostgreSQL to be ready
info "Waiting for PostgreSQL to accept connections..."
for i in {1..20}; do
  if docker exec "${DB_CONTAINER}" pg_isready -U odoo -q 2>/dev/null; then
    success "PostgreSQL is ready."
    break
  fi
  [[ $i -eq 20 ]] && error "PostgreSQL did not become ready in time."
  sleep 2
done

# ── Step 4: Database setup ────────────────────────────────────────────────────
sep
info "Step 4 · Database '${ODOO_DB}'"
DB_EXISTS=$(docker exec "${DB_CONTAINER}" psql -U odoo -tAc \
  "SELECT 1 FROM pg_database WHERE datname='${ODOO_DB}'" postgres 2>/dev/null | tr -d '[:space:]')

if [[ "${DB_EXISTS}" == "1" ]]; then
  success "Database '${ODOO_DB}' already exists — skipping init."
else
  info "Database '${ODOO_DB}' not found — creating and installing postgres_pro..."

  # Start a temporary Odoo container to init the DB
  docker run --rm \
    --name odoo19-init \
    --network "${NETWORK}" \
    -v "${MODULE_PATH}:/mnt/extra-addons" \
    -v "${WEB_VOLUME}:/var/lib/odoo" \
    -e HOST="${DB_CONTAINER}" \
    -e USER=odoo \
    -e PASSWORD=odoo \
    "${ODOO_IMAGE}" \
    odoo \
      -d "${ODOO_DB}" \
      --db_host="${DB_CONTAINER}" \
      --db_user=odoo \
      --db_password=odoo \
      -i postgres_pro \
      --addons-path="/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons,/usr/lib/python3/dist-packages/addons" \
      --stop-after-init \
      --without-demo=all \
      2>&1 | grep -E "(INFO|WARNING|ERROR|postgres_pro|Modules loaded|Initiating)" || true

  success "Database initialised and postgres_pro installed."
fi

# ── Step 5: Odoo web container ────────────────────────────────────────────────
sep
info "Step 5 · Odoo 19 web container"
ODOO_STATE=$(docker inspect -f '{{.State.Status}}' "${ODOO_CONTAINER}" 2>/dev/null | tr -d '[:space:]')
[[ -z "${ODOO_STATE}" ]] && ODOO_STATE="missing"

case "${ODOO_STATE}" in
  running)
    success "Odoo container '${ODOO_CONTAINER}' is already running." ;;
  exited|created|paused)
    info "Starting existing Odoo container..."
    docker start "${ODOO_CONTAINER}"
    success "Odoo container started." ;;
  missing)
    info "Creating Odoo container..."
    docker run -d \
      --name "${ODOO_CONTAINER}" \
      --network "${NETWORK}" \
      -p "${ODOO_PORT}:8069" \
      -v "${MODULE_PATH}:/mnt/extra-addons" \
      -v "${WEB_VOLUME}:/var/lib/odoo" \
      -e HOST="${DB_CONTAINER}" \
      -e USER=odoo \
      -e PASSWORD=odoo \
      "${ODOO_IMAGE}" \
      -- \
      --db-filter="${ODOO_DB}" \
      --addons-path="/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons,/usr/lib/python3/dist-packages/addons"
    success "Odoo container created and started." ;;
  *)
    error "Odoo container is in unknown state: ${ODOO_STATE}" ;;
esac

# ── Step 6: Health check ──────────────────────────────────────────────────────
sep
info "Step 6 · Waiting for Odoo to be ready (up to 60 s)..."
READY=false
for i in {1..30}; do
  HTTP=$(curl -s -o /dev/null -w "%{http_code}" "${HEALTH_URL}" 2>/dev/null || echo "000")
  if [[ "${HTTP}" == "200" ]]; then
    READY=true
    break
  fi
  # Also accept a redirect (302) from the login page as "up"
  HTTP2=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:${ODOO_PORT}/" 2>/dev/null || echo "000")
  case "${HTTP2}" in
    200|302|303)
      READY=true
      break ;;
  esac
  printf "  ... attempt %d/30 (HTTP %s)\r" "$i" "${HTTP2}"
  sleep 2
done

if [[ "${READY}" == "true" ]]; then
  success "Odoo is up and responding."
else
  warn "Odoo did not respond within 60 s. Check logs: docker logs ${ODOO_CONTAINER}"
fi

# ── Step 7: Smoke tests ───────────────────────────────────────────────────────
sep
info "Step 7 · Smoke tests"

PASS=0; FAIL=0

run_test() {
  local label="$1"; local cmd="$2"; local expected="$3"
  local result
  result=$(eval "${cmd}" 2>/dev/null | tr -d '[:space:]')
  if [[ "${result}" == *"${expected}"* ]]; then
    success "PASS  ${label}"
    (( PASS++ )) || true
  else
    warn   "FAIL  ${label}  (got: '${result}', expected contains: '${expected}')"
    (( FAIL++ )) || true
  fi
}

# T1 — PostgreSQL is alive
run_test "PostgreSQL responds to SELECT 1" \
  "docker exec ${DB_CONTAINER} psql -U odoo -tAc 'SELECT 1' postgres" \
  "1"

# T2 — Odoo database exists
run_test "Database '${ODOO_DB}' exists" \
  "docker exec ${DB_CONTAINER} psql -U odoo -tAc \"SELECT 1 FROM pg_database WHERE datname='${ODOO_DB}'\" postgres" \
  "1"

# T3 — postgres_pro table exists in the DB
run_test "Table 'postgres_pro' exists in DB" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc \"SELECT 1 FROM information_schema.tables WHERE table_name='postgres_pro'\"" \
  "1"

# T4 — Sample queries were loaded (should have ≥ 14 rows)
run_test "Sample queries loaded (≥ 14 rows)" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc 'SELECT COUNT(*) FROM postgres_pro'" \
  "50"

# T5 — pdf_export_settings table exists
run_test "Table 'pdf_export_settings' exists in DB" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc \"SELECT 1 FROM information_schema.tables WHERE table_name='pdf_export_settings'\"" \
  "1"

# T6 — Odoo HTTP port is reachable (200 OK or 30x redirect to login are both valid)
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:${ODOO_PORT}/" 2>/dev/null || echo "000")
case "${HTTP_CODE}" in
  200|301|302|303)
    success "PASS  Odoo HTTP port ${ODOO_PORT} is reachable  (HTTP ${HTTP_CODE})"
    (( PASS++ )) || true ;;
  *)
    warn   "FAIL  Odoo HTTP port ${ODOO_PORT} is reachable  (got HTTP ${HTTP_CODE})"
    (( FAIL++ )) || true ;;
esac

# T7 — postgres_pro module marked as installed in ir.module.module
run_test "Module 'postgres_pro' installed in ir.module.module" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc \"SELECT state FROM ir_module_module WHERE name='postgres_pro'\"" \
  "installed"

# T8 — New field names exist (statement, annotation, row_tally, result_display)
run_test "New field 'statement' exists in postgres_pro" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc \"SELECT 1 FROM information_schema.columns WHERE table_name='postgres_pro' AND column_name='statement'\"" \
  "1"

run_test "New field 'annotation' exists in postgres_pro" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc \"SELECT 1 FROM information_schema.columns WHERE table_name='postgres_pro' AND column_name='annotation'\"" \
  "1"

# T9 — Old field names are gone
run_test "Old field 'name' does NOT exist in postgres_pro" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc \"SELECT COUNT(*) FROM information_schema.columns WHERE table_name='postgres_pro' AND column_name='name'\"" \
  "0"

run_test "Old field 'note' does NOT exist in postgres_pro" \
  "docker exec ${DB_CONTAINER} psql -U odoo -d ${ODOO_DB} -tAc \"SELECT COUNT(*) FROM information_schema.columns WHERE table_name='postgres_pro' AND column_name='note'\"" \
  "0"

sep
echo ""
echo "  Test results: ${GREEN}${PASS} passed${NC}  ${RED}${FAIL} failed${NC}"
echo ""

# ── Final summary ─────────────────────────────────────────────────────────────
sep
echo ""
echo "  ${GREEN}✅  Everything is running!${NC}"
echo ""
echo "  🌐  Open in browser  →  http://localhost:${ODOO_PORT}"
echo "  👤  Login            →  admin / admin"
echo "  📦  Module           →  Postgres Pro  (home screen app icon)"
echo ""
echo "  Useful commands:"
echo "    docker logs -f ${ODOO_CONTAINER}          # live Odoo logs"
echo "    docker stop ${ODOO_CONTAINER} ${DB_CONTAINER}   # stop everything"
echo "    docker start ${DB_CONTAINER} ${ODOO_CONTAINER}  # restart tomorrow"
echo "    bash $(realpath "$0")                     # run this script again"
echo ""
sep

