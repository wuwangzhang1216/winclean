@echo off
:: WinClean Launcher - Automatically requests admin privileges
:: 自动请求管理员权限的WinClean启动器

title WinClean Launcher

:: Check if running as admin
net session >nul 2>&1
if %errorLevel% == 0 (
    :: Already admin, run the app directly
    echo Starting WinClean...
    cd /d "%~dp0winclean-app"
    npm run tauri:dev
) else (
    :: Not admin, request elevation
    echo Requesting administrator privileges...
    echo 正在请求管理员权限...
    powershell -Command "Start-Process cmd -ArgumentList '/c cd /d %~dp0winclean-app && npm run tauri:dev' -Verb RunAs"
    exit
)