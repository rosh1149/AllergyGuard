$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Push-Location $RepoRoot
try {
    docker compose -f docker-compose.test.yml up -d test-db
    $env:TEST_DATABASE_URL = "postgresql+psycopg://allergyguard_test:allergyguard_test@localhost:5434/allergyguard_test"
    Push-Location (Join-Path $RepoRoot "backend")
    try {
        python -m pytest -q @args
    } finally {
        Pop-Location
    }
} finally {
    Pop-Location
}
