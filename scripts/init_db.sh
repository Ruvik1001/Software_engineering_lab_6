#!/usr/bin/env bash
set -euo pipefail

# Применяет schema.sql (и опционально data.sql) вручную. Требуется psql в PATH.
# Использование: ./scripts/init_db.sh   или   WITH_DATA=1 ./scripts/init_db.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ROOT_DIR}/config/postgres/.env_example"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "Missing ${ENV_FILE}" >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "${ENV_FILE}"
set +a

PGHOST="${POSTGRES_HOST:-127.0.0.1}"
PGPORT="${POSTGRES_PORT:-15432}"
export PGPASSWORD="${POSTGRES_PASSWORD}"

psql -h "${PGHOST}" -p "${PGPORT}" -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -v ON_ERROR_STOP=1 -f "${ROOT_DIR}/schema.sql"

if [[ "${WITH_DATA:-0}" == "1" ]]; then
  psql -h "${PGHOST}" -p "${PGPORT}" -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -v ON_ERROR_STOP=1 -f "${ROOT_DIR}/data.sql"
fi

echo "Done."
