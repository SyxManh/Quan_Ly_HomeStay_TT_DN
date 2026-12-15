@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Dang tao moi truong Python cho may nay...
    py -3 -m venv .venv
    if errorlevel 1 python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto failed
".venv\Scripts\python.exe" -c "import mysql.connector, dotenv; from PIL import Image" >nul 2>&1
if errorlevel 1 (
    echo Dang cai thu vien. Lan dau can ket noi Internet...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt --disable-pip-version-check
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -X utf8 -m server.local_demo %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo Chua chay duoc. May can Python 3.10+ va MySQL Server 8.x.
echo Doc file DOC_TRUOC_KHI_GUI_CHO_BAN.txt va thong bao loi phia tren.
pause
exit /b 1
