@echo off
rem One-step start for ZIMBA: double-click this file.
rem First run installs what is needed, then starts ZIMBA and opens the page in your browser.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start.ps1
if errorlevel 1 (
    echo.
    echo ZIMBA did not start. Read the message above, fix it, then run start.bat again.
    pause
)
