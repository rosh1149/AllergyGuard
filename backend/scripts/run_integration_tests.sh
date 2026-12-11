#!/usr/bin/env sh
set -eu
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$REPO_ROOT"
docker compose -f docker-compose.test.yml up -d test-db
export TEST_DATABASE_URL="postgresql+psycopg://allergyguard_test:allergyguard_test@localhost:5434/allergyguard_test"
cd backend
python -m pytest -q "$@"
