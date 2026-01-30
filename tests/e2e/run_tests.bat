@echo off
REM E2E Test Runner for AI Smart Apply
REM This script runs Selenium E2E tests with various options

setlocal enabledelayedexpansion

echo ============================================
echo     AI Smart Apply - E2E Test Runner
echo ============================================
echo.

REM Navigate to tests directory
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if virtual environment exists in main project
set "VENV_PATH=..\..\venv"
if exist "%VENV_PATH%\Scripts\activate.bat" (
    echo Activating virtual environment...
    call "%VENV_PATH%\Scripts\activate.bat"
) else (
    echo No virtual environment found, using system Python
)

REM Install test dependencies if needed
echo.
echo Checking test dependencies...
pip install -q -r requirements.txt >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
)

echo.
echo Select test suite to run:
echo [1] All E2E tests
echo [2] Job Posting tests only
echo [3] Automation Workflow tests only
echo [4] Extension tests only
echo [5] Quick smoke test (fast)
echo [6] Full test with HTML report
echo [7] Run specific test file
echo [Q] Quit
echo.

set /p choice="Enter your choice (1-7 or Q): "

if /i "%choice%"=="Q" goto :end
if "%choice%"=="1" goto :all_tests
if "%choice%"=="2" goto :job_tests
if "%choice%"=="3" goto :automation_tests
if "%choice%"=="4" goto :extension_tests
if "%choice%"=="5" goto :smoke_test
if "%choice%"=="6" goto :full_report
if "%choice%"=="7" goto :specific_test

echo Invalid choice. Running all tests...
goto :all_tests

:all_tests
echo.
echo Running ALL E2E tests...
echo ----------------------------------------
pytest . -v --tb=short
goto :end

:job_tests
echo.
echo Running Job Posting tests...
echo ----------------------------------------
pytest test_job_posting.py -v --tb=short
goto :end

:automation_tests
echo.
echo Running Automation Workflow tests...
echo ----------------------------------------
pytest test_automation_workflow.py -v --tb=short
goto :end

:extension_tests
echo.
echo Running Extension tests...
echo ----------------------------------------
pytest test_extension.py -v --tb=short -m extension
goto :end

:smoke_test
echo.
echo Running Quick Smoke Test...
echo ----------------------------------------
pytest . -v --tb=short -m "not slow" --maxfail=3
goto :end

:full_report
echo.
echo Running Full Test Suite with HTML Report...
echo ----------------------------------------
set "timestamp=%date:~-4%%date:~4,2%%date:~7,2%_%time:~0,2%%time:~3,2%"
set "timestamp=%timestamp: =0%"
pytest . -v --tb=long --html=reports/e2e_report_%timestamp%.html --self-contained-html
echo.
echo Report saved to: reports\e2e_report_%timestamp%.html
goto :end

:specific_test
echo.
set /p testfile="Enter test file name (e.g., test_job_posting.py): "
if exist "%testfile%" (
    echo Running %testfile%...
    pytest %testfile% -v --tb=short
) else (
    echo File not found: %testfile%
)
goto :end

:end
echo.
echo ============================================
echo     Tests completed
echo ============================================
echo.
pause
