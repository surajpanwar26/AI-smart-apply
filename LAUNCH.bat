@echo off
REM ============================================================
REM AI Smart Apply - EASY LAUNCHER
REM Double-click this file to start the application!
REM ============================================================

title AI Smart Apply

color 0B
echo.
echo  ╔════════════════════════════════════════════════════════╗
echo  ║                                                        ║
echo  ║        🚀 AI SMART APPLY - JOB AUTOMATION 🚀          ║
echo  ║                                                        ║
echo  ║   Intelligent Resume Tailoring + Auto-Apply System    ║
echo  ║                                                        ║
echo  ╚════════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

REM ========================
REM Check Prerequisites
REM ========================
echo  [CHECKING REQUIREMENTS...]
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  ❌ ERROR: Python not found!
    echo     Please install Python 3.10+ from https://python.org
    echo.
    pause
    exit /b 1
)
echo  ✓ Python found

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  ❌ ERROR: Node.js not found!
    echo     Please install Node.js from https://nodejs.org
    echo.
    pause
    exit /b 1
)
echo  ✓ Node.js found
echo.

REM ========================
REM Clean up old processes
REM ========================
echo  [CLEANING UP OLD PROCESSES...]

REM Kill any existing AI Smart Apply windows
taskkill /FI "WINDOWTITLE eq AI Smart Apply Backend*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq AI Smart Apply Frontend*" /F >nul 2>&1

REM Kill processes using our ports (8000 and 5173)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000.*LISTENING" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173.*LISTENING" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)

echo  ✓ Ports cleared
echo.

REM ========================
REM Install Dependencies (First Run)
REM ========================
echo  [CHECKING DEPENDENCIES...]

REM Backend dependencies
pip show django >nul 2>&1
if errorlevel 1 (
    echo  Installing Python packages... (first time only)
    pip install -r backend\requirements.txt -q
    echo  ✓ Python packages installed
) else (
    echo  ✓ Python packages ready
)

REM Frontend dependencies
if not exist "frontend\node_modules" (
    echo  Installing frontend packages... (first time only)
    cd frontend
    call npm install --silent
    cd ..
    echo  ✓ Frontend packages installed
) else (
    echo  ✓ Frontend packages ready
)

REM Electron dependencies
if not exist "electron\node_modules" (
    echo  Installing Electron packages... (first time only)
    cd electron
    call npm install --silent
    cd ..
    echo  ✓ Electron packages installed
) else (
    echo  ✓ Electron packages ready
)

echo.
echo  ╔════════════════════════════════════════════════════════╗
echo  ║               🔄 STARTING APPLICATION 🔄               ║
echo  ╚════════════════════════════════════════════════════════╝
echo.

REM ========================
REM Start Backend (Hidden Window)
REM ========================
echo  [1/3] Starting Backend Server (localhost:8000)...
start "AI Smart Apply Backend" /min cmd /c "cd /d "%~dp0backend" && python manage.py runserver 8000 --noreload"

REM Wait for backend to initialize
echo       Waiting for backend to be ready...
timeout /t 4 /nobreak >nul

REM ========================
REM Start Frontend Dev Server (Hidden Window)
REM ========================
echo  [2/3] Starting Frontend Server (localhost:5173)...
start "AI Smart Apply Frontend" /min cmd /c "cd /d "%~dp0frontend" && npm run dev"

REM Wait for frontend to initialize
echo       Waiting for frontend to be ready...
timeout /t 5 /nobreak >nul

REM ========================
REM Start Electron App
REM ========================
echo  [3/3] Starting Desktop Application...
echo.
echo  ╔════════════════════════════════════════════════════════╗
echo  ║                                                        ║
echo  ║   ✅ APPLICATION STARTED SUCCESSFULLY!                ║
echo  ║                                                        ║
echo  ║   The AI Smart Apply desktop window should open now.  ║
echo  ║                                                        ║
echo  ║   📌 TIP: Keep this window open while using the app.  ║
echo  ║   📌 Close this window to shut down all services.     ║
echo  ║                                                        ║
echo  ╚════════════════════════════════════════════════════════╝
echo.

cd electron
call npm run dev
cd ..

REM ========================
REM Cleanup on Exit
REM ========================
echo.
echo  Shutting down services...

REM Kill backend and frontend processes
taskkill /FI "WINDOWTITLE eq AI Smart Apply Backend*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq AI Smart Apply Frontend*" /F >nul 2>&1

REM Also kill by port to be thorough
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000.*LISTENING" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173.*LISTENING" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)

echo  ✓ All services stopped.
echo.
echo  Thank you for using AI Smart Apply!
echo.
pause
