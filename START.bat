@echo off
REM ============================================================
REM AI Smart Apply - Quick Start (Electron Only)
REM For full dev mode with hot reload, use dev.bat instead
REM ============================================================

title AI Smart Apply

echo.
echo  ========================================================
echo       AI Smart Apply - Quick Start
echo  ========================================================
echo.
echo  NOTE: This starts Electron only (shows fallback page).
echo  For full development with backend + frontend, run dev.bat
echo.

cd /d "%~dp0"

REM Check prerequisites
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Install from https://nodejs.org
    pause
    exit /b 1
)

REM Check if Electron dependencies are installed
if not exist "electron\node_modules" (
    echo Installing Electron dependencies...
    cd electron
    call npm install
    cd ..
)

REM Start the Electron app
echo Starting Electron...
cd electron
call npm run dev
cd ..

pause
