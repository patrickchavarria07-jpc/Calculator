@echo off
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -c "import sys" >nul 2>nul
    if not errorlevel 1 (
        py -3 calculator.py
        if errorlevel 1 pause
        exit /b
    )
)
python -c "import sys" >nul 2>nul
if errorlevel 1 (
    echo Python 3 is not installed or is not available on PATH.
    echo This calculator requires Python 3 with Tkinter, but no pip packages.
    pause
    exit /b 1
)
python -c "import sys; sys.exit(sys.version_info[0] != 3)" >nul 2>nul
if errorlevel 1 (
    echo The python command is not Python 3.
    pause
    exit /b 1
)
python calculator.py
if errorlevel 1 pause
