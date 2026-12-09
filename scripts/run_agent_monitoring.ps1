param(
    [string]$Event,
    [switch]$ScanWeekly,
    [string]$ReportsDirectory = "reports/weekly",
    [int]$MaxReports = 4,
    [string]$RunsRoot = "ai/runs",
    [string]$RunId,
    [string]$TriggerSource = "manual"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = "$(Join-Path $root 'packages');$root"
$python = Join-Path $root ".venv\Scripts\python.exe"
$arguments = @(
    (Join-Path $PSScriptRoot "run_agent_monitoring.py"),
    "--runs-root", (Join-Path $root $RunsRoot),
    "--trigger-source", $TriggerSource
)

if ($Event) {
    $arguments += @("--event", (Join-Path $root $Event))
} elseif ($ScanWeekly) {
    $arguments += @(
        "--scan-weekly",
        "--reports-directory", $ReportsDirectory,
        "--max-reports", "$MaxReports"
    )
} else {
    throw "Specify -Event or -ScanWeekly."
}

if ($RunId) {
    $arguments += @("--run-id", $RunId)
}

& $python @arguments
exit $LASTEXITCODE
