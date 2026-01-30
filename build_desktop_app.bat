@echo off
REM ============================================================
REM AI Smart Apply - Electron Desktop App Builder
REM Creates a professional desktop app with auto-update
REM ============================================================

title Building AI Smart Apply Desktop App

echo.
echo  ========================================================
echo     Building AI Smart Apply Desktop Application
echo  ========================================================
echo.

cd /d "%~dp0"

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Install from https://nodejs.org
    pause
    exit /b 1
)

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+
    pause
    exit /b 1
)

echo [1/5] Building Frontend...
cd frontend
call npm install
call npm run build
cd ..

if errorlevel 1 (
    echo [WARNING] Frontend build had issues, continuing...
)

echo [2/5] Installing Electron dependencies...
cd electron
call npm install

echo [3/5] Building Desktop Application...
call npm run build:win

if errorlevel 1 (
    echo [ERROR] Electron build failed
    cd ..
    pause
    exit /b 1
)

cd ..

echo.
echo  ========================================================
echo  SUCCESS! Desktop app created in: dist-electron
echo  
echo  Files created:
echo    - AI Smart Apply Setup.exe (installer)
echo    - AI Smart Apply-portable.exe (portable version)
echo  ========================================================
echo.

pause
