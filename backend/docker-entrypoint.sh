#!/bin/sh
set -eu

alembic upgrade head

if [ "${MUNICIPALDATA_IMPORT_REFERENCE:-true}" = "true" ]; then
  municipaldata-import-ibge --source bundled
fi

if [ "${MUNICIPALDATA_RUN_DEMO_SEED:-false}" = "true" ]; then
  municipaldata-seed-demo
fi

exec "$@"
