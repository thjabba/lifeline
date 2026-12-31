@echo off
rem Double-click to install Free Rio. Everything goes into the folder you choose: no system-wide changes.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
echo.
pause
