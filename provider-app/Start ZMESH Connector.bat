@echo off
:: ZMESH Connector - Windows Launcher
:: Double-click this file to start the agent

title ZMESH Connector Agent

echo ========================================
echo         ZMESH Connector Agent
echo ========================================
echo.

:: Check for Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10 or later.
    echo Visit: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [OK] Python found

:: Check/create virtual environment
if not exist ".venv" (
    echo [..] Creating virtual environment...
    python -m venv .venv
)

:: Activate venv
call .venv\Scripts\activate.bat

:: Install dependencies
if not exist ".venv\.installed" (
    echo [..] Installing dependencies...
    pip install -q httpx pystray pillow
    echo. > .venv\.installed
)

echo [OK] Dependencies installed
echo.

:: Check for API key
if not defined ZMESH_API_KEY (
    if not exist "config.json" (
        echo [!] No API key found!
        echo.
        echo Please enter your API key from the ZMESH dashboard:
        set /p API_KEY="> "
        
        if not "!API_KEY!"=="" (
            set ZMESH_API_KEY=!API_KEY!
            echo set ZMESH_API_KEY=!API_KEY!> .env.bat
            echo [OK] API key saved
        )
    )
)

:: Load saved env if exists
if exist ".env.bat" call .env.bat

echo.
echo Starting ZMESH Connector...
echo ----------------------------------------
echo.

:: Run the agent
python main.py

:: Keep window open on error
if errorlevel 1 (
    echo.
    echo Agent stopped.
    pause
)
