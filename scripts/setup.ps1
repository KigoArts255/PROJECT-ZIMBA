# One-time setup. Run from the project root:
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1          (runtime only)
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Dev     (also test tools)
# If a "wheels" folder exists in the project root, packages install from it with no internet.
param([switch]$Dev)
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\.."

function Run-Checked($exe, $argList) {
    & $exe @argList
    if ($LASTEXITCODE -ne 0) { throw "Command failed (exit $LASTEXITCODE): $exe $($argList -join ' ')" }
}

python --version
if (-not (Test-Path .venv\Scripts\python.exe)) { Run-Checked "python" @("-m", "venv", ".venv") }
$py = ".\.venv\Scripts\python.exe"

$req = if ($Dev) { "backend\requirements-dev.txt" } else { "backend\requirements.txt" }
$pipArgs = @("-m", "pip", "install", "--disable-pip-version-check", "-r", $req)

if (Test-Path wheels) {
    Write-Host "Installing from local 'wheels' folder (offline)."
    $pipArgs += @("--no-index", "--find-links", "wheels")
} else {
    Write-Host "Installing from the internet. On a weak connection, retries are automatic."
    $pipArgs += @("--retries", "10", "--timeout", "60")
}
Run-Checked $py $pipArgs

if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
Write-Host "Setup complete. Run scripts\run.ps1 to start ZIMBA."
