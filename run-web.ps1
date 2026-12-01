param(
    [ValidateRange(1, 65535)][int]$Port = 5173,
    [ValidateRange(1, 65535)][int]$ApiPort = 8766
)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Join-Path $PSScriptRoot 'mochivocab_app')
try {
    $webPython = Join-Path (Get-Location).Path '.venv-web\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $webPython)) {
        python -m venv .venv-web
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the web environment.' }
    }

    & $webPython -B -c 'import fastapi, uvicorn, edge_tts, psycopg_pool, jwt'
    if ($LASTEXITCODE -ne 0) {
        & $webPython -m pip install -r requirements-web.txt
        if ($LASTEXITCODE -ne 0) { throw 'Could not install the web API dependencies.' }
    }

    if (-not (Test-Path -LiteralPath 'web\node_modules\vite\bin\vite.js') -or
        -not (Test-Path -LiteralPath 'web\node_modules\@supabase\supabase-js\package.json')) {
        npm.cmd --prefix web ci --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw 'Could not install the web frontend dependencies.' }
    }

    & $webPython -B -m scripts.run_web --port $Port --api-port $ApiPort
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
