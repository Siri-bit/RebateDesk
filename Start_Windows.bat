@echo off
setlocal
cd /d "%~dp0"
title RebateDesk
if exist ".venv\Scripts\python.exe" goto dependencies
echo Creating a local Python environment for RebateDesk...
py -3.11 -m venv .venv 2>nul
if not errorlevel 1 goto dependencies
py -3 -m venv .venv 2>nul
if not errorlevel 1 goto dependencies
python -m venv .venv
if errorlevel 1 goto failed
:dependencies
".venv\Scripts\python.exe" -c "import sys;sys.exit(sys.version_info < (3, 11))"
if errorlevel 1 goto failed
if exist ".venv\rebatedesk-ready" goto launch
echo Installing packages. The first start needs an internet connection.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo ready> ".venv\rebatedesk-ready"
:launch
echo Keep this window open. Press Ctrl+C to stop.
if /I "%~1"=="ibm" (
    ".venv\Scripts\python.exe" check_ibm.py --start
) else (
    set "REBATE_MODE=local"
    ".venv\Scripts\python.exe" launch.py
)
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo Check any message above. Check Python 3.11 or newer, internet access during setup and port availability.
echo Read README.md for manual setup and troubleshooting.
pause
exit /b 1
