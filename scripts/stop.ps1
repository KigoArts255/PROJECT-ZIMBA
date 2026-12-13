# Stops a ZIMBA that is running in the background (for example after autostart).
$root = (Resolve-Path "$PSScriptRoot\..").Path
$mine = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -match "^python" -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith("$root\.venv", [StringComparison]::OrdinalIgnoreCase)
}
$helpers = Get-CimInstance Win32_Process | Where-Object { $_.Name -match "^powershell" -and $_.CommandLine -match "speech_host\.ps1" }
foreach ($p in @($mine) + @($helpers)) { if ($p) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue } }
Write-Host "ZIMBA stopped."
