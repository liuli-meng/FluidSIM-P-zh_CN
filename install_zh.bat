@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found in PATH.
    echo Please install Python 3.10+ and check "Add python.exe to PATH", then run this file again.
    pause
    exit /b 1
)
python easy_install.py %*
pause
