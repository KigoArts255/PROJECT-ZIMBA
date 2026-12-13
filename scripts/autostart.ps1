# Start ZIMBA hidden every time you sign in to Windows, so a double clap or "Zimba" works right away.
#   powershell -ExecutionPolicy Bypass -File scripts\autostart.ps1            turn on
#   powershell -ExecutionPolicy Bypass -File scripts\autostart.ps1 -Disable   turn off
# While it runs, ZIMBA keeps the microphone open to hear the wake signals. Audio is processed in memory
# and never saved or sent anywhere. The "Microphone off" button in the page closes the microphone.
param([switch]$Disable)
$ErrorActionPreference = "Stop"
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "ZIMBA.lnk"
if ($Disable) {
    Remove-Item $link -ErrorAction SilentlyContinue
    Write-Host "ZIMBA will no longer start with Windows."
    return
}
$root = (Resolve-Path "$PSScriptRoot\..").Path
if (-not (Test-Path "$root\.venv\Scripts\python.exe")) { throw "Run scripts\setup.ps1 first." }
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$shortcut.TargetPath = "powershell.exe"
$shortcut.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$root\scripts\run.ps1`""
$shortcut.WorkingDirectory = $root
$shortcut.WindowStyle = 7
$shortcut.Description = "ZIMBA voice assistant"
$shortcut.Save()
Write-Host "ZIMBA will start hidden when you sign in. Stop it any time with scripts\stop.ps1."
