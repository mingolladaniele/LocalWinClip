@echo off
setlocal
cd /d "%~dp0"
echo Installing LocalWinClip...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -DesktopShortcut -AutoStart -LaunchNow
if errorlevel 1 (
    echo.
    echo Installation failed.
    pause
    exit /b 1
)
echo.
pause
