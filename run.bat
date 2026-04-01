@echo off
REM Financial Reconciliation System - Windows Quick Start
REM This batch file sets up and runs the system

echo.
echo ============================================================================
echo Financial Reconciliation System - Windows Setup
echo ============================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found!
    echo Please install Python 3.9+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo Python found:
python --version
echo.

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pip not found!
    echo Please install Python correctly
    pause
    exit /b 1
)

echo.
echo Installing dependencies...
echo.

REM Install requirements
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo ============================================================================
echo Setup complete! Running reconciliation demo...
echo ============================================================================
echo.

REM Run the demo
python quickstart.py

echo.
echo ============================================================================
echo Demo complete! Check reconciliation_results.json for detailed results
echo ============================================================================
echo.
echo Next command to run tests:
echo   pytest test_reconciliation.py -v
echo.

pause
