@echo off
setlocal
cd /d "%~dp0"
if not exist "Game-Manager-Launcher.pyw" (
    echo Extract the entire ZIP first.
    pause
    exit /b 1
)
where pyw.exe >nul 2>&1
if not errorlevel 1 (
    start "" pyw.exe -3 "%~dp0Game-Manager-Launcher.pyw"
    exit /b 0
)
where pythonw.exe >nul 2>&1
if not errorlevel 1 (
    start "" pythonw.exe "%~dp0Game-Manager-Launcher.pyw"
    exit /b 0
)
echo Python with Tkinter is required for the GUI launcher.
echo Install Python 3.10 or newer from python.org, or open the HTML directly.
pause
