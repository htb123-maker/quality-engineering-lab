param(
    [string]$Tasks = "ai/evals/golden_tasks/monitoring.yaml",
    [string]$OutputRoot = "ai/eval-runs"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = "$(Join-Path $root 'packages');$root"
$python = Join-Path $root ".venv\Scripts\python.exe"

& $python `
    (Join-Path $PSScriptRoot "evaluate_agent_monitoring.py") `
    --tasks (Join-Path $root $Tasks) `
    --output-root (Join-Path $root $OutputRoot)
exit $LASTEXITCODE
