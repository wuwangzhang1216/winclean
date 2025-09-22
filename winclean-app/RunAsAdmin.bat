@echo off
:: WinClean - Run as Administrator
:: This batch file will launch WinClean with administrator privileges

echo Starting WinClean with Administrator privileges...

:: Check for admin rights
net session >nul 2>&1
if %errorLevel% == 0 (
    echo Already running as Administrator
    start "" "%~dp0src-tauri\target\release\WinClean.exe"
) else (
    echo Requesting Administrator privileges...
    powershell -Command "Start-Process '%~dp0src-tauri\target\release\WinClean.exe' -Verb RunAs"
)

exit