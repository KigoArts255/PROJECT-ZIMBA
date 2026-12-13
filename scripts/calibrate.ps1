# Checks your microphone for clap wake. Run:  powershell -ExecutionPolicy Bypass -File scripts\calibrate.ps1
$ErrorActionPreference = "Stop"
if (-not (Test-Path "$PSScriptRoot\..\.venv\Scripts\python.exe")) { throw "Run scripts\setup.ps1 first." }
Set-Location "$PSScriptRoot\..\backend"
& ..\.venv\Scripts\python.exe calibrate.py
