# Run in a dedicated PowerShell window from a configured Vaani checkout.
[CmdletBinding()]
param([switch] $CheckOnly)

$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Backend environment missing. Follow One-time setup in README.md.'
}
$required = 'frontend\dist\index.html', 'frontend\dist\assets'
foreach ($path in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $path))) {
        throw 'Frontend build missing. Run pnpm.cmd build in frontend.'
    }
}
$model = $env:TRIQUERY_BGE_M3_PATH
if (-not $model) { $model = Join-Path $PSScriptRoot 'models\bge-m3' }
if ($model -match '^[\\/]{2}' -or -not [IO.Path]::IsPathRooted($model)) {
    throw 'Use a local absolute path for TRIQUERY_BGE_M3_PATH.'
}
foreach ($file in 'config.json', 'pytorch_model.bin', 'tokenizer.json', '1_Pooling\config.json') {
    if (-not (Test-Path -LiteralPath (Join-Path $model $file) -PathType Leaf)) {
        throw "BGE-M3 file missing: $file. See README.md for local setup."
    }
}

Push-Location (Join-Path $PSScriptRoot 'backend')
try {
    $env:HF_HUB_OFFLINE = '1'
    $env:HF_HUB_DISABLE_TELEMETRY = '1'
    $env:LANGSMITH_TRACING = 'false'
    & $python -c 'import sys; from app.vaani import setup; sys.exit(setup())'
    if ($LASTEXITCODE -ne 0) { throw 'Startup check failed. See README.md for the local Ollama command.' }
    Write-Output 'Vaani API imported. UI build and core BGE files present. Local Ollama lists qwen3:4b.'
    if (-not $CheckOnly) {
        Write-Output 'Open http://127.0.0.1:8000/ after startup completes. Press Ctrl+C here to stop.'
        & $python -m uvicorn app.vaani:app --host 127.0.0.1 --port 8000 --workers 1
        if ($LASTEXITCODE -ne 0) { throw "Vaani exited with code $LASTEXITCODE." }
    }
}
finally {
    Pop-Location
}
