@echo off
setlocal
title Game Account Manager
cd /d "%~dp0"
if not exist "Game-Manager-Multi-Game.html" (
    echo Missing Game-Manager-Multi-Game.html. Extract the entire ZIP first.
    pause
    exit /b 1
)
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0manager.py"
    goto done
)
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    python "%~dp0manager.py"
    goto done
)
echo Python 3.10 or newer is required for the local server.
echo Install Python from https://www.python.org/downloads/
echo Or open the HTML file directly in your browser.
:done
pause
