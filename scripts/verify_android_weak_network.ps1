[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Serial,

    [string]$Output = "artifacts\performance\week30\android\weak-network.json",

    [ValidateRange(1, 60000)]
    [int]$LatencyMs = 5000
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$collector = Join-Path $PSScriptRoot "verify_android_weak_network.py"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Project virtual environment was not found. Run 'uv sync' first."
}

Push-Location -LiteralPath $root
try {
    & $python $collector `
        --serial $Serial `
        --latency-ms $LatencyMs `
        --output $Output
    if ($LASTEXITCODE -ne 0) {
        throw "Android weak-network verification failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
