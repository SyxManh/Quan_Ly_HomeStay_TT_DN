@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Hay chay setup.bat va cau hinh MySQL truoc.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m server.seed_danang_center %*
if errorlevel 1 (
    echo Nhap du lieu chua hoan tat. Kiem tra thong bao phia tren.
    pause
    exit /b 1
)
pause
