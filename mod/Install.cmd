@echo off
rem Double-click to install Free Rio. Everything goes into the folder you choose: no system-wide changes.
if not exist "%~dp0install.ps1" (
  echo Extract the whole ZIP first, then open this file from the extracted folder.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
echo.
pause
