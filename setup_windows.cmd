@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_windows.ps1"
set "setup_status=%errorlevel%"
echo.
if not "%setup_status%"=="0" echo Setup failed. Please send the error output to the team.
pause
exit /b %setup_status%
