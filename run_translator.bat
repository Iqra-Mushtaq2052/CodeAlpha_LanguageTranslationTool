@echo off
title AeroTranslate Launcher
echo ===================================================
echo   AeroTranslate - Automating Setup and Launching...
echo ===================================================
echo.

echo Step 1: Checking and installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [WARNING] Some dependencies could not be installed automatically.
    echo Attempting to launch the app anyway...
    echo.
) else (
    echo [SUCCESS] Dependencies checked successfully.
    echo.
)

echo Step 2: Launching AeroTranslate GUI...
python translator.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] The application crashed or failed to launch.
    echo Please review the error messages printed above.
    echo.
    pause
)
