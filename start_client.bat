@echo off
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
if not exist .venv\Scripts\python.exe (
  echo Chua tao moi truong ao. Hay chay setup.bat truoc.
  pause
  exit /b 1
)
call .venv\Scripts\activate
python -m client.main
pause
