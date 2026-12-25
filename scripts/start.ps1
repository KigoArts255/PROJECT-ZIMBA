# One-step start for ZIMBA: sets up on first run, starts the server, and opens the page
# in the default browser when it is ready. Double-click start.bat, or run:
#   powershell -ExecutionPolicy Bypass -File scripts\start.ps1
$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $root

$py = Join-Path $root ".venv\Scripts\python.exe"
$envFile = Join-Path $root "backend\.env"

if (-not (Test-Path $py)) {
    Write-Host "First run: setting up ZIMBA. This can take a minute..."
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "setup.ps1")
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $py)) { throw "Setup did not finish. Fix the error above and try again." }
}
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $root "backend\.env.example") $envFile
}

$port = 8000
if (Test-Path $envFile) {
    $match = Select-String -Path $envFile -Pattern '^\s*ZIMBA_PORT\s*=\s*(\d+)' | Select-Object -Last 1
    if ($match) { $port = [int]$match.Matches[0].Groups[1].Value }
}
$url = "http://127.0.0.1:$port/"

# Wait for the server to answer, then open the page. If startup fails the job is removed
# below without opening anything.
$opener = Start-Job -ScriptBlock {
    param($page)
    for ($i = 0; $i -lt 60; $i++) {
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $page -TimeoutSec 1 | Out-Null
            Start-Process $page
            return
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
} -ArgumentList $url

Write-Host "Starting ZIMBA at $url  (press Ctrl+C to stop)"
try {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "run.ps1")
} finally {
    Remove-Job $opener -Force -ErrorAction SilentlyContinue
}
