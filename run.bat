@echo off
REM Launch Deep-Cycle: Contractor 79 on Windows.
REM First run creates a private virtual environment in .venv and installs pygame-ce.
setlocal
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    %PY% -m venv .venv || goto nopython
)
if not exist ".venv\.deps-ok" (
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
    echo ok> ".venv\.deps-ok"
)
start "" ".venv\Scripts\pythonw.exe" main.py %*
exit /b 0

:nopython
echo Python 3.10 or newer is required: https://www.python.org/downloads/
echo During setup tick "Add python.exe to PATH", then run this file again.
pause
exit /b 1

:failed
echo Installing dependencies failed. Check your internet connection and try again.
pause
exit /b 1
