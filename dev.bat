@echo off
REM ============================================================
REM AI Smart Apply - Full Development Mode
REM Runs backend, frontend, AND Electron with hot reload
REM ============================================================

title AI Smart Apply - Full Dev Mode

echo.
echo  ========================================================
echo     AI Smart Apply - Full Development Mode
echo  ========================================================
echo.

cd /d "%~dp0"

REM Check prerequisites
echo [SETUP] Checking prerequisites...

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+
    pause
    exit /b 1
)
echo   [OK] Python found

node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Install from https://nodejs.org
    pause
    exit /b 1
)
echo   [OK] Node.js found

REM Install Python dependencies if needed
echo.
echo [1/5] Checking Python dependencies...
pip show django >nul 2>&1
if errorlevel 1 (
    echo   Installing Python dependencies...
    pip install -r backend\requirements.txt -q
    if errorlevel 1 (
        echo [ERROR] Failed to install Python dependencies
        pause
        exit /b 1
    )
)
echo   [OK] Python dependencies ready

REM Install frontend dependencies if needed
echo [2/5] Checking frontend dependencies...
if not exist "frontend\node_modules" (
    echo   Installing frontend dependencies...
    cd frontend
    call npm install
    cd ..
)
echo   [OK] Frontend dependencies ready

REM Install Electron dependencies if needed
echo [3/5] Checking Electron dependencies...
if not exist "electron\node_modules" (
    echo   Installing Electron dependencies...
    cd electron
    call npm install
    cd ..
)
echo   [OK] Electron dependencies ready

echo.
echo  ========================================================
echo     Starting All Services (3 windows will open)
echo  ========================================================
echo.

REM Start backend in new window (keep open with /k)
echo [4/5] Starting Python backend on port 8000...
start "AI Smart Apply - Backend" cmd /k "cd /d ""%~dp0"" && python run.py --backend-only"

REM Wait for backend to initialize
timeout /t 4 /nobreak >nul

REM Start frontend dev server in new window (keep open with /k)
echo [5/5] Starting Frontend dev server on port 5173...
start "AI Smart Apply - Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"

REM Wait for frontend to initialize
timeout /t 6 /nobreak >nul

REM Start Electron in this window
echo.
echo  Starting Electron desktop app...
echo  (Close this window to stop Electron)
echo.
cd electron
call npm run dev
cd ..

pause
