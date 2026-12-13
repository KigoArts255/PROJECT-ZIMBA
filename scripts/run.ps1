$ErrorActionPreference = "Stop"
if (-not (Test-Path "$PSScriptRoot\..\.venv\Scripts\python.exe")) {
    throw "Setup has not finished. Run scripts\setup.ps1 first."
}
Set-Location "$PSScriptRoot\..\backend"
& ..\.venv\Scripts\python.exe run.py
