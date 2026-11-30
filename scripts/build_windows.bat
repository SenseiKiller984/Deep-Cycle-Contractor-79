@echo off
REM Build a standalone DeepCycle-Contractor79.exe into dist\
setlocal
cd /d "%~dp0\.."
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -m pip install -r requirements-dev.txt || exit /b 1
%PY% scripts\build.py
