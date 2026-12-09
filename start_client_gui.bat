@echo off
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
if not exist .venv\Scripts\python.exe (
  echo Hay chay setup.bat truoc.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m client.gui_main
if errorlevel 1 pause
