@echo off
setlocal
cd /d "%~dp0"
title PhotoSort Agent v0.2 - INSTALL
echo PhotoSort Agent v0.2 - INSTALL
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install.ps1" -Mode Install
set "ExitCode=%ERRORLEVEL%"
if not "%ExitCode%"=="0" echo.
if not "%ExitCode%"=="0" echo PhotoSort exited with code %ExitCode%. Read the error above.
if "%ExitCode%"=="0" echo.
if "%ExitCode%"=="0" echo PhotoSort command completed successfully.
pause
exit /b %ExitCode%
